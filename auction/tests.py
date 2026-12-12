from datetime import timedelta
from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AuctionBid, AuctionEvent


class LiveAuctionTests(TestCase):
    def setUp(self):
        AuctionEvent.objects.all().delete()
        now = timezone.now()
        self.event = AuctionEvent.objects.create(
            slug="test-live-art",
            title="Test Live Artwork",
            is_demo=True,
            opening_bid=Decimal("48500.00"),
            current_bid=Decimal("48500.00"),
            minimum_increment=Decimal("1500.00"),
            current_bidder="Opening bid",
            starts_at=now - timedelta(minutes=5),
            ends_at=now + timedelta(hours=1),
        )

    def test_accepts_minimum_bid_and_updates_status(self):
        response = self.client.post(
            reverse("place_bid"),
            {"bidder_name": "Collector", "amount": "50000.00"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["next_minimum_bid"], "$51,500")
        self.event.refresh_from_db()
        self.assertEqual(self.event.current_bid, Decimal("50000.00"))
        self.assertEqual(self.event.current_bidder, "Collector")
        self.assertEqual(AuctionBid.objects.filter(event=self.event).count(), 1)
        status_response = self.client.get(reverse("auction_status"))
        self.assertEqual(status_response.json()["bid_count"], 1)
        self.assertEqual(status_response.json()["current_bid"], "$50,000")

    def test_rejects_bid_below_next_minimum(self):
        response = self.client.post(
            reverse("place_bid"),
            {"bidder_name": "Collector", "amount": "49999.99"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["next_minimum_bid"], "$50,000")
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_rejects_malformed_bid(self):
        response = self.client.post(
            reverse("place_bid"),
            {"bidder_name": "Collector", "amount": "50,000"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid bid amount", response.json()["error"])
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_bid_submission_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            reverse("place_bid"),
            {"bidder_name": "Collector", "amount": "50000"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_rejects_bid_after_auction_ends(self):
        self.event.ends_at = timezone.now() - timedelta(seconds=1)
        self.event.save(update_fields=["ends_at"])

        response = self.client.post(
            reverse("place_bid"),
            {"bidder_name": "Collector", "amount": "50000"},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["state"], "ended")
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_live_page_and_homepage_link_to_event(self):
        live_response = self.client.get(reverse("live_auction"))
        home_response = self.client.get(reverse("home"))
        auctions_response = self.client.get(reverse("auctions"))

        self.assertEqual(live_response.status_code, 200)
        self.assertContains(live_response, "Test Live Artwork")
        self.assertContains(home_response, reverse("live_auction"))
        self.assertContains(auctions_response, "HAPPENING NOW")
