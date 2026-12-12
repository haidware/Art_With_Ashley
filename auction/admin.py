from django.contrib import admin

from .models import AuctionBid, AuctionBidder, AuctionEvent


class AuctionBidderInline(admin.TabularInline):
    model = AuctionBidder
    extra = 0
    can_delete = False
    fields = ("slot_number", "display_name", "email", "joined_at")
    readonly_fields = fields
    ordering = ("slot_number",)
    show_change_link = True


@admin.register(AuctionEvent)
class AuctionEventAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "is_demo",
        "starts_at",
        "ends_at",
        "opening_bid",
        "current_bid",
    )
    list_filter = ("is_demo",)
    search_fields = ("title", "slug")
    readonly_fields = ("current_bid", "current_bidder", "created_at")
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
