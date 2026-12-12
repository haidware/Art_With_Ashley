from datetime import timedelta
from decimal import Decimal

from django.db import migrations
from django.utils import timezone


DEMO_SLUG = "african-heritage-portrait-demo"


def create_demo_auction(apps, schema_editor):
    AuctionEvent = apps.get_model("auction", "AuctionEvent")
    AuctionBid = apps.get_model("auction", "AuctionBid")
    now = timezone.now()
    event, created = AuctionEvent.objects.using(
        schema_editor.connection.alias
    ).get_or_create(
        slug=DEMO_SLUG,
        defaults={
            "title": "African Heritage Portrait",
            "is_demo": True,
            "opening_bid": Decimal("48500.00"),
            "current_bid": Decimal("48500.00"),
            "minimum_increment": Decimal("1500.00"),
            "current_bidder": "AWA Opening Bid",
            "starts_at": now,
            "ends_at": now + timedelta(days=1),
        },
    )
    if created:
        AuctionBid.objects.using(schema_editor.connection.alias).create(
            event=event,
            bidder_name="AWA Opening Bid",
            amount=Decimal("48500.00"),
        )


def remove_demo_auction(apps, schema_editor):
    AuctionEvent = apps.get_model("auction", "AuctionEvent")
    AuctionEvent.objects.using(schema_editor.connection.alias).filter(
        slug=DEMO_SLUG
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_demo_auction, remove_demo_auction),
    ]
