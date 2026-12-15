from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    AuctionBid,
    AuctionEvent,
    HeritageArtwork,
    HeritageArtworkImage,
)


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
            current_bidder="",
            starts_at=now - timedelta(minutes=5),
            ends_at=now + timedelta(hours=1),
        )

    def test_accepts_minimum_bid_and_updates_status(self):
        first_bid = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "First Collector",
                "email": "first@example.com",
                "amount": "50000.00",
                "slot_number": "1",
            },
        )
        second_bid = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Second Collector",
                "email": "second@example.com",
                "amount": "51500.00",
                "slot_number": "2",
            },
        )
        leading_bid = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "First Collector",
                "email": "first@example.com",
                "amount": "53000.00",
                "slot_number": "1",
            },
        )

        self.assertEqual(first_bid.status_code, 201)
        self.assertEqual(second_bid.status_code, 201)
        self.assertEqual(leading_bid.status_code, 201)
        self.assertEqual(leading_bid.json()["next_minimum_bid"], "$54,500")
        self.event.refresh_from_db()
        self.assertEqual(self.event.current_bid, Decimal("53000.00"))
        self.assertEqual(self.event.current_bidder, "First Collector")
        self.assertEqual(AuctionBid.objects.filter(event=self.event).count(), 3)
        slots = list(
            self.event.participants.order_by("slot_number").values_list(
                "display_name", "slot_number"
            )
        )
        self.assertEqual(slots, [("First Collector", 1), ("Second Collector", 2)])
        status_response = self.client.get(reverse("auction_status"))
        status = status_response.json()
        self.assertEqual(status["bid_count"], 3)
        self.assertEqual(status["participant_count"], 2)
        self.assertEqual(status["current_bid"], "$53,000")
        self.assertEqual(status["participants"][0]["highest_bid"], "$53,000")
        self.assertTrue(status["participants"][0]["is_leading"])
        self.assertFalse(status["participants"][1]["is_leading"])

    def test_rejects_bid_below_next_minimum(self):
        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "49999.99",
                "slot_number": "1",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["next_minimum_bid"], "$50,000")
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_rejects_malformed_bid(self):
        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50,000",
                "slot_number": "1",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid bid amount", response.json()["error"])
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_requires_an_available_selected_seat(self):
        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50000",
                "slot_number": "1",
            },
        )
        self.assertEqual(response.status_code, 201)

        taken_seat = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Another Collector",
                "email": "another@example.com",
                "amount": "51500",
                "slot_number": "1",
            },
        )
        available_seat = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Another Collector",
                "email": "another@example.com",
                "amount": "51500",
                "slot_number": "7",
            },
        )

        self.assertEqual(taken_seat.status_code, 409)
        self.assertIn("already been taken", taken_seat.json()["error"])
        self.assertEqual(available_seat.status_code, 201)
        self.assertEqual(
            self.event.participants.get(email="another@example.com").slot_number,
            7,
        )

    def test_rejects_bid_without_selected_seat(self):
        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50000",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Choose an available seat", response.json()["error"])
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_status_and_bid_target_the_selected_auction_event(self):
        other_event = AuctionEvent.objects.create(
            slug="other-live-art",
            title="Another Live Artwork",
            is_demo=False,
            opening_bid=Decimal("700.00"),
            current_bid=Decimal("700.00"),
            minimum_increment=Decimal("25.00"),
            current_bidder="",
            starts_at=timezone.now() - timedelta(minutes=5),
            ends_at=timezone.now() + timedelta(hours=2),
        )

        status = self.client.get(
            reverse("auction_status"),
            {"event": other_event.slug},
        ).json()
        response = self.client.post(
            reverse("place_bid"),
            {
                "event_slug": other_event.slug,
                "bidder_name": "Other Collector",
                "email": "other@example.com",
                "amount": "725",
                "slot_number": "4",
            },
        )

        self.assertEqual(status["title"], other_event.title)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["slot_number"], 4)
        self.event.refresh_from_db()
        other_event.refresh_from_db()
        self.assertEqual(self.event.current_bid, Decimal("48500.00"))
        self.assertEqual(other_event.current_bid, Decimal("725.00"))

    def test_existing_bidder_must_keep_their_selected_seat(self):
        first = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50000",
                "slot_number": "3",
            },
        )
        changed_seat = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "51500",
                "slot_number": "4",
            },
        )
        repeated_seat = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "51500",
                "slot_number": "3",
            },
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(changed_seat.status_code, 409)
        self.assertEqual(repeated_seat.status_code, 201)
        self.assertEqual(self.event.participants.get().slot_number, 3)

    def test_bid_submission_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50000",
                "slot_number": "1",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_rejects_bid_after_auction_ends(self):
        self.event.ends_at = timezone.now() - timedelta(seconds=1)
        self.event.save(update_fields=["ends_at"])

        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Collector",
                "email": "collector@example.com",
                "amount": "50000",
                "slot_number": "1",
            },
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["state"], "ended")
        self.assertEqual(AuctionBid.objects.count(), 0)

    def test_ended_auction_announces_winner_in_their_slot(self):
        bid_response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Winner",
                "email": "winner@example.com",
                "amount": "50000",
                "slot_number": "1",
            },
        )
        self.assertEqual(bid_response.status_code, 201)
        self.event.ends_at = timezone.now() - timedelta(seconds=1)
        self.event.save(update_fields=["ends_at"])

        page = self.client.get(reverse("live_auction"))
        status = self.client.get(reverse("auction_status")).json()

        self.assertContains(page, "Congratulations! You won this lot.")
        self.assertEqual(status["winner"], "Winner")
        self.assertEqual(status["state"], "ended")

    def test_live_page_renders_numbered_bidder_seats_and_bid_choices(self):
        response = self.client.get(reverse("live_auction"))

        self.assertContains(response, 'aria-label="Seat 1: available"')
        self.assertContains(response, 'aria-label="Seat 35: available"')
        self.assertContains(response, 'data-live-state="live"')
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="slot_number"')
        self.assertContains(response, 'data-seat-number="1"')
        self.assertContains(response, "Choose seat")
        self.assertContains(response, 'data-bid-choices')
        self.assertContains(response, "Going for")

    def test_bidder_email_is_saved_and_not_public_in_status(self):
        response = self.client.post(
            reverse("place_bid"),
            {
                "bidder_name": "Private Collector",
                "email": "Private@example.com",
                "amount": "50000",
                "slot_number": "4",
            },
        )

        self.assertEqual(response.status_code, 201)
        participant = self.event.participants.get()
        self.assertEqual(participant.email, "private@example.com")
        self.assertNotIn(
            "email",
            self.client.get(reverse("auction_status")).json()["participants"][0],
        )

    def test_rejects_missing_or_invalid_email(self):
        for email in ("", "not-an-email"):
            with self.subTest(email=email):
                response = self.client.post(
                    reverse("place_bid"),
                    {
                        "bidder_name": "Collector",
                        "email": email,
                        "amount": "50000",
                        "slot_number": "1",
                    },
                )

                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.event.participants.count(), 0)

    def test_same_bidder_email_keeps_one_seat(self):
        bid_data = {
            "bidder_name": "Collector",
            "email": "collector@example.com",
            "amount": "50000",
            "slot_number": "6",
        }
        first = self.client.post(reverse("place_bid"), bid_data)
        bid_data["amount"] = "51500"
        second = self.client.post(reverse("place_bid"), bid_data)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(self.event.participants.count(), 1)

    def test_django_admin_is_staff_only_and_exposes_lot_settings(self):
        from django.contrib.auth import get_user_model

        admin_url = reverse("admin:auction_auctionevent_change", args=[self.event.pk])
        self.assertEqual(self.client.get(admin_url).status_code, 302)

        admin_user = get_user_model().objects.create_superuser(
            username="auction-admin",
            email="admin@example.com",
            password="secure-test-password",
        )
        self.client.force_login(admin_user)
        response = self.client.get(admin_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "artwork_image_url")
        self.assertContains(response, "minimum_increment")
        self.assertContains(response, "starts_at")
        preview_url = reverse(
            "admin:auction_auctionevent_live_preview",
            args=[self.event.pk],
        )
        preview = self.client.get(preview_url)
        self.assertEqual(preview.status_code, 200)
        self.assertContains(preview, "Admin live preview")
        self.assertContains(
            preview,
            f'data-status-url="/live-auction/status/?event={self.event.slug}"',
        )
        self.assertNotContains(preview, 'data-bid-form')
        self.client.logout()
        self.assertEqual(self.client.get(preview_url).status_code, 302)

    def test_artwork_video_is_rendered_when_configured(self):
        self.event.video_url = "https://media.example.com/artwork-tour.mp4"
        self.event.save(update_fields=["video_url"])

        response = self.client.get(reverse("live_auction"))

        self.assertContains(response, "<video", html=False)
        self.assertContains(response, self.event.video_url)

    def test_ended_auction_with_no_bids_has_no_winner(self):
        self.event.ends_at = timezone.now() - timedelta(seconds=1)
        self.event.save(update_fields=["ends_at"])

        page = self.client.get(reverse("live_auction"))
        status = self.client.get(reverse("auction_status")).json()

        self.assertContains(page, "This auction ended without any bids.")
        self.assertIsNone(status["winner"])

    def test_live_page_and_homepage_link_to_event(self):
        live_response = self.client.get(reverse("live_auction"))
        home_response = self.client.get(reverse("home"))
        auctions_response = self.client.get(reverse("auctions"))

        self.assertEqual(live_response.status_code, 200)
        self.assertContains(live_response, "Test Live Artwork")
        self.assertContains(home_response, reverse("live_auction"))
        self.assertContains(auctions_response, "HAPPENING NOW")


class HeritageCollectionTests(TestCase):
    def setUp(self):
        self.pending_artwork = HeritageArtwork.objects.create(
            title="Family Heirloom",
            slug="family-heirloom",
            category="Sculpture",
            description="A carved heirloom held by one family for generations.",
            image_url="https://images.example.com/heirloom.jpg",
        )
        self.certified_artwork = HeritageArtwork.objects.create(
            title="Ceremonial Bronze Figure",
            slug="ceremonial-bronze-figure",
            category="Sculpture",
            description="A detailed bronze figure with a documented family history.",
            image_url="https://images.example.com/bronze-main.jpg",
            period="Early 20th century",
            culture_or_region="West Africa",
            materials="Bronze",
            provenance_statement="Inherited within the family across four generations.",
            estimate_low=Decimal("15000"),
            estimate_high=Decimal("35000"),
            certification_status=HeritageArtwork.CertificationStatus.CERTIFIED,
            certifying_agency="Independent Heritage Institute",
            certification_reference="IHI-2042",
            certification_date=timezone.localdate(),
        )
        HeritageArtworkImage.objects.create(
            artwork=self.certified_artwork,
            image_url="https://images.example.com/bronze-detail.jpg",
            caption="Detail view",
            sort_order=1,
        )

    def test_only_certified_artworks_are_listed_on_home_and_collection(self):
        home = self.client.get(reverse("home"))
        collection = self.client.get(reverse("collections"))

        self.assertContains(home, "Ceremonial Bronze Figure")
        self.assertNotContains(home, "Family Heirloom")
        self.assertContains(collection, "Ceremonial Bronze Figure")
        self.assertNotContains(collection, "Family Heirloom")
        self.assertContains(
            collection,
            reverse("artwork_detail", args=[self.certified_artwork.slug]),
        )

    def test_detail_shows_artwork_gallery_provenance_and_certification(self):
        response = self.client.get(
            reverse("artwork_detail", args=[self.certified_artwork.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.certified_artwork.image_url)
        self.assertContains(response, "https://images.example.com/bronze-detail.jpg")
        self.assertContains(response, "Independent Heritage Institute")
        self.assertContains(response, "IHI-2042")
        self.assertContains(response, "four generations")
        self.assertContains(response, "$15,000 – $35,000")

    def test_unapproved_artwork_detail_is_not_public(self):
        response = self.client.get(
            reverse("artwork_detail", args=[self.pending_artwork.slug])
        )

        self.assertEqual(response.status_code, 404)

    def test_certification_requires_agency_and_date(self):
        artwork = HeritageArtwork(
            title="Unreviewed Object",
            slug="unreviewed-object",
            category="Artifact",
            description="A submitted object.",
            image_url="https://images.example.com/object.jpg",
            certification_status=HeritageArtwork.CertificationStatus.CERTIFIED,
        )

        with self.assertRaises(ValidationError) as error:
            artwork.full_clean()

        self.assertIn("certifying_agency", error.exception.message_dict)
        self.assertIn("certification_date", error.exception.message_dict)

    def test_staff_can_manage_certification_and_gallery_in_admin(self):
        from django.contrib.auth import get_user_model

        admin_user = get_user_model().objects.create_superuser(
            username="heritage-admin",
            email="heritage-admin@example.com",
            password="secure-test-password",
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse(
                "admin:auction_heritageartwork_change",
                args=[self.certified_artwork.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "certifying_agency")
        self.assertContains(response, "certification_date")
        self.assertContains(response, "image_url")
        self.assertContains(response, "Family history and provenance")
