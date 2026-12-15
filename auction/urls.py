from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("auctions/", views.auctions, name="auctions"),
    path("live-auction/", views.live_auction, name="live_auction"),
    path("live-auction/status/", views.auction_status, name="auction_status"),
    path("live-auction/bid/", views.place_bid, name="place_bid"),
    path("explore/", views.explore, name="explore"),
    path("marketplace/", views.marketplace, name="marketplace"),
    path("sell/", views.sell, name="sell"),
    path("about/", views.about, name="about"),
    path("collections/", views.collections, name="collections"),
    path("collections/<slug:slug>/", views.artwork_detail, name="artwork_detail"),
    path("calendar/", views.calendar, name="calendar"),
    path("private-sales/", views.private_sales, name="private_sales"),
]
