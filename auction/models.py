from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class HeritageArtwork(models.Model):
    class CertificationStatus(models.TextChoices):
        UNDER_REVIEW = "under_review", "Under review"
        VERIFIED = "verified", "Verified"
        CERTIFIED = "certified", "Certified for sale"
        NOT_APPROVED = "not_approved", "Not approved"

    title = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    category = models.CharField(max_length=80)
    description = models.TextField()
    image_url = models.URLField(help_text="Publicly reachable image URL.")
    period = models.CharField(max_length=120, blank=True)
    culture_or_region = models.CharField(max_length=160, blank=True)
    materials = models.CharField(max_length=180, blank=True)
    provenance_statement = models.TextField(
        blank=True,
        help_text="Public summary of the documented ownership and family history.",
    )
    estimate_low = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    estimate_high = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    certification_status = models.CharField(
        max_length=20,
        choices=CertificationStatus.choices,
        default=CertificationStatus.UNDER_REVIEW,
    )
    certifying_agency = models.CharField(max_length=180, blank=True)
    certification_reference = models.CharField(max_length=120, blank=True)
    certification_date = models.DateField(null=True, blank=True)
    auction_event = models.OneToOneField(
        "AuctionEvent",
        on_delete=models.SET_NULL,
        related_name="heritage_artwork",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.estimate_low is not None and self.estimate_high is not None:
            if self.estimate_high < self.estimate_low:
                raise ValidationError(
                    {"estimate_high": "The high estimate must be at least the low estimate."}
                )
        if self.certification_status == self.CertificationStatus.CERTIFIED:
            missing = {}
            if not self.certifying_agency.strip():
                missing["certifying_agency"] = (
                    "Enter the certifying agency before approving this artwork."
                )
            if self.certification_date is None:
                missing["certification_date"] = (
                    "Enter the certification date before approving this artwork."
                )
            if missing:
                raise ValidationError(missing)

    @property
    def estimate_display(self):
        if self.estimate_low is None or self.estimate_high is None:
            return ""
        return f"${self.estimate_low:,.0f} – ${self.estimate_high:,.0f}"


class HeritageArtworkImage(models.Model):
    artwork = models.ForeignKey(
        HeritageArtwork, on_delete=models.CASCADE, related_name="gallery_images"
    )
    image_url = models.URLField(help_text="Publicly reachable image URL.")
    caption = models.CharField(max_length=180, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.caption or f"Image of {self.artwork}"


class AuctionEvent(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=140)
    description = models.TextField(blank=True, default="")
    artwork_image_url = models.URLField(blank=True, default="")
    video_url = models.URLField(blank=True, default="")
    is_demo = models.BooleanField(default=True)
    opening_bid = models.DecimalField(max_digits=12, decimal_places=2)
    current_bid = models.DecimalField(max_digits=12, decimal_places=2)
    minimum_increment = models.DecimalField(max_digits=10, decimal_places=2)
    current_bidder = models.CharField(blank=True, max_length=60)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["starts_at"]

    @property
    def next_minimum_bid(self):
        return self.current_bid + self.minimum_increment


class AuctionBidder(models.Model):
    event = models.ForeignKey(
        AuctionEvent, on_delete=models.CASCADE, related_name="participants"
    )
    display_name = models.CharField(max_length=60)
    email = models.EmailField(blank=True, null=True)
    slot_number = models.PositiveIntegerField()
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["slot_number"]
        constraints = [
            models.UniqueConstraint(
                "event",
                Lower("email"),
                condition=Q(email__isnull=False),
                name="unique_bidder_email_per_event",
            ),
            models.UniqueConstraint(
                fields=["event", "display_name"],
                name="unique_bidder_name_per_event",
            ),
            models.UniqueConstraint(
                fields=["event", "slot_number"],
                name="unique_bidder_slot_per_event",
            ),
        ]


class AuctionBid(models.Model):
    event = models.ForeignKey(
        AuctionEvent, on_delete=models.CASCADE, related_name="bids"
    )
    bidder = models.ForeignKey(
        AuctionBidder, on_delete=models.CASCADE, related_name="bids"
    )
    bidder_name = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="auction_bid_amount_positive",
            ),
        ]
