from django.db import models
from django.db.models import Q


class AuctionEvent(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=140)
    is_demo = models.BooleanField(default=True)
    opening_bid = models.DecimalField(max_digits=12, decimal_places=2)
    current_bid = models.DecimalField(max_digits=12, decimal_places=2)
    minimum_increment = models.DecimalField(max_digits=10, decimal_places=2)
    current_bidder = models.CharField(max_length=60)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["starts_at"]

    @property
    def next_minimum_bid(self):
        return self.current_bid + self.minimum_increment


class AuctionBid(models.Model):
    event = models.ForeignKey(
        AuctionEvent, on_delete=models.CASCADE, related_name="bids"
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
