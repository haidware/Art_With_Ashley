from django.contrib import admin
from django.shortcuts import get_object_or_404, render
from django.urls import path, reverse
from django.utils.html import format_html

from .models import (
    AuctionBid,
    AuctionBidder,
    AuctionEvent,
    HeritageArtwork,
    HeritageArtworkImage,
)
from .views import build_live_auction_context


class AuctionBidderInline(admin.TabularInline):
    model = AuctionBidder
    extra = 0
    can_delete = False
    fields = ("slot_number", "display_name", "email", "joined_at")
    readonly_fields = fields
    ordering = ("slot_number",)
    show_change_link = True


class HeritageArtworkImageInline(admin.TabularInline):
    model = HeritageArtworkImage
    extra = 1
    fields = ("image_url", "caption", "sort_order")


@admin.register(HeritageArtwork)
class HeritageArtworkAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "certification_status",
        "certifying_agency",
        "auction_event",
    )
    list_filter = ("certification_status", "category")
    search_fields = ("title", "category", "culture_or_region", "certifying_agency")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    inlines = (HeritageArtworkImageInline,)
    fieldsets = (
        (
            "Artwork",
            {
                "fields": (
                    "title",
                    "slug",
                    "category",
                    "description",
                    "image_url",
                    "period",
                    "culture_or_region",
                    "materials",
                )
            },
        ),
        (
            "Family history and provenance",
            {"fields": ("provenance_statement",)},
        ),
        (
            "Valuation and auction",
            {
                "fields": (
                    "estimate_low",
                    "estimate_high",
                    "auction_event",
                )
            },
        ),
        (
            "Certification review",
            {
                "fields": (
                    "certification_status",
                    "certifying_agency",
                    "certification_reference",
                    "certification_date",
                ),
                "description": (
                    "Only certified works appear publicly. Enter the agency and "
                    "certification date before marking a work certified."
                ),
            },
        ),
        ("Record", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(AuctionEvent)
class AuctionEventAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "is_demo",
        "starts_at",
        "ends_at",
        "opening_bid",
        "current_bid",
        "live_preview_link",
    )
    list_filter = ("is_demo",)
    search_fields = ("title", "slug")
    readonly_fields = (
        "current_bid",
        "current_bidder",
        "created_at",
        "live_preview_link",
    )
    inlines = (AuctionBidderInline,)
    fieldsets = (
        (
            "Artwork",
            {
                "fields": (
                    "title",
                    "slug",
                    "description",
                    "artwork_image_url",
                    "video_url",
                    "live_preview_link",
                ),
                "description": (
                    "Use publicly reachable image and video URLs. File uploads "
                    "will be available after persistent media storage is configured."
                ),
            },
        ),
        (
            "Bidding",
            {
                "fields": (
                    "opening_bid",
                    "minimum_increment",
                    "current_bid",
                    "current_bidder",
                    "is_demo",
                )
            },
        ),
        (
            "Schedule",
            {"fields": ("starts_at", "ends_at", "created_at")},
        ),
    )

    def get_urls(self):
        custom_urls = [
            path(
                "<int:object_id>/live-preview/",
                self.admin_site.admin_view(self.live_preview_view),
                name="auction_auctionevent_live_preview",
            ),
        ]
        return custom_urls + super().get_urls()

    def live_preview_view(self, request, object_id):
        event = get_object_or_404(AuctionEvent, pk=object_id)
        context = build_live_auction_context(event, admin_preview=True)
        return render(request, "auction/live_auction.html", context)

    @admin.display(description="Live preview")
    def live_preview_link(self, obj):
        if obj is None or obj.pk is None:
            return "Save this auction to preview it."
        url = reverse("admin:auction_auctionevent_live_preview", args=[obj.pk])
        return format_html(
            '<a href="{}" target="_blank" rel="noopener">Open preview</a>',
            url,
        )

    def save_model(self, request, obj, form, change):
        if not change or not obj.bids.exists():
            obj.current_bid = obj.opening_bid
            obj.current_bidder = ""
        super().save_model(request, obj, form, change)


@admin.register(AuctionBidder)
class AuctionBidderAdmin(admin.ModelAdmin):
    list_display = ("slot_number", "display_name", "email", "event", "joined_at")
    list_filter = ("event",)
    search_fields = ("display_name", "email", "event__title")
    readonly_fields = ("event", "display_name", "email", "slot_number", "joined_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuctionBid)
class AuctionBidAdmin(admin.ModelAdmin):
    list_display = ("event", "bidder_name", "amount", "created_at")
    list_filter = ("event",)
    search_fields = ("bidder_name", "bidder__email", "event__title")
    readonly_fields = ("event", "bidder", "bidder_name", "amount", "created_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
