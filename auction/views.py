import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Count, Max
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import AuctionBid, AuctionEvent


ARTWORKS = [
    {
        "title": "Modern African Art Collection",
        "artist": "Curated works by emerging artists",
        "date": "Dec 20, 2026",
        "time": "6:00 PM (EST)",
        "estimate": "$20,000 – $40,000",
        "price": "$28,500",
        "image": "/static/images/portrait-art.jpg",
        "category": "Portraiture",
    },
    {
        "title": "African Sculptures & Heritage",
        "artist": "A celebration of craft and culture",
        "date": "Dec 22, 2026",
        "time": "6:00 PM (EST)",
        "estimate": "$15,000 – $35,000",
        "price": "$18,200",
        "image": "/static/images/sculpture-art.jpg",
        "category": "Sculpture",
    },
    {
        "title": "Global Art Masters Collection",
        "artist": "Landscapes from around the world",
        "date": "Dec 27, 2026",
        "time": "6:00 PM (EST)",
        "estimate": "$30,000 – $60,000",
        "price": "$36,000",
        "image": "/static/images/landscape-art.jpg",
        "category": "Painting",
    },
    {
        "title": "Contemporary African Art",
        "artist": "Color, identity and new perspectives",
        "date": "Dec 30, 2026",
        "time": "6:00 PM (EST)",
        "estimate": "$12,000 – $25,000",
        "price": "$16,800",
        "image": "/static/images/contemporary-art.jpg",
        "category": "Contemporary",
    },
]

PAGE_CONTENT = {
    "auctions": {
        "eyebrow": "BID WITH CONFIDENCE",
        "title": "Auctions",
        "subtitle": "Discover exceptional works and make them part of your story.",
        "description": "Join collectors around the world for thoughtfully curated live and timed auctions. Every work is selected for its artistry, provenance and cultural significance.",
        "image": ARTWORKS[0]["image"],
        "button": "Explore upcoming auctions",
        "section_title": "Upcoming auctions",
        "active": "Auctions",
    },
    "explore": {
        "eyebrow": "ART, CULTURE & STORY",
        "title": "Explore Art",
        "subtitle": "Find the piece that speaks to you.",
        "description": "Browse original works from celebrated masters and a new generation of artists. Explore by medium, movement or the story behind the work.",
        "image": ARTWORKS[2]["image"],
        "button": "Browse the collection",
        "section_title": "Discover exceptional works",
        "active": "Explore Art",
    },
    "marketplace": {
        "eyebrow": "ART FOR EVERY COLLECTOR",
        "title": "The Marketplace",
        "subtitle": "Collect something extraordinary.",
        "description": "Discover a considered selection of paintings, sculpture and contemporary works, chosen by our specialists and available to collect today.",
        "image": ARTWORKS[3]["image"],
        "button": "Shop available art",
        "section_title": "Available to collect",
        "active": "Marketplace",
    },
    "sell": {
        "eyebrow": "SELL WITH AWA",
        "title": "Your art. A global audience.",
        "subtitle": "Let the right collectors find your work.",
        "description": "Our specialists bring your work to a worldwide community of collectors, with thoughtful guidance from valuation through to sale.",
        "image": "/static/images/sell-showcase.jpg",
        "button": "Request a valuation",
        "section_title": "A thoughtful approach to selling",
        "active": "Sell With AWA",
    },
    "about": {
        "eyebrow": "OUR STORY",
        "title": "Art With Ashley",
        "subtitle": "Art. Culture. Legacy.",
        "description": "We connect people with art that moves them. Rooted in a love of culture and a belief in the power of collecting, AWA makes the art world more welcoming and more connected.",
        "image": "/static/images/private-gallery.jpg",
        "button": "Meet Art With Ashley",
        "section_title": "A world brought together by art",
        "active": "About AWA",
    },
    "collections": {
        "eyebrow": "CURATED WITH CARE",
        "title": "AWA Collections",
        "subtitle": "Exceptional art, thoughtfully brought together.",
        "description": "Explore collections shaped around artists, ideas and the stories that make each work worth collecting.",
        "image": ARTWORKS[0]["image"],
        "button": "Explore collections",
        "section_title": "Featured collections",
        "active": "AWA Collections",
    },
    "calendar": {
        "eyebrow": "SAVE THE DATE",
        "title": "Auction Calendar",
        "subtitle": "Your next discovery is just around the corner.",
        "description": "Plan ahead with our upcoming auction schedule. From contemporary highlights to heritage collections, find the sale for you.",
        "image": ARTWORKS[1]["image"],
        "button": "View upcoming sales",
        "section_title": "Coming up",
        "active": "Auctions",
    },
    "private_sales": {
        "eyebrow": "COLLECT ON YOUR TERMS",
        "title": "Private Sales",
        "subtitle": "Exceptional works. A more personal approach.",
        "description": "Our specialists offer discreet access to remarkable works, with a tailored experience shaped around your collection and interests.",
        "image": ARTWORKS[1]["image"],
        "button": "Enquire about private sales",
        "section_title": "Discover selected works",
        "active": "Marketplace",
    },
}


def home(request):
    return render(
        request,
        "auction/home.html",
        {"artworks": ARTWORKS, "live_event": get_live_event_context()},
    )


def get_live_event():
    now = timezone.now()
    return (
        AuctionEvent.objects.filter(
            starts_at__lte=now,
            ends_at__gt=now,
        )
        .order_by("ends_at")
        .first()
    )


def get_current_event():
    event = get_live_event()
    if event:
        return event
    event = AuctionEvent.objects.filter(starts_at__gt=timezone.now()).order_by(
        "starts_at"
    ).first()
    if event:
        return event
    return AuctionEvent.objects.order_by("-starts_at").first()


def format_money(amount):
    if amount == amount.to_integral_value():
        return f"${amount:,.0f}"
    return f"${amount:,.2f}"


def get_live_event_context():
    event = get_live_event()
    if event is None:
        return None
    return {
        "event": event,
        "current_bid": format_money(event.current_bid),
        "next_minimum_bid": format_money(event.next_minimum_bid),
    }


def event_state(event, now=None):
    now = now or timezone.now()
    if now < event.starts_at:
        return "scheduled"
    if now >= event.ends_at:
        return "ended"
    return "live"


@require_GET
def live_auction(request):
    event = get_current_event()
    if event is None:
        return render(request, "auction/no_live_auction.html", status=404)
    state = event_state(event)
    participants = event.participants.annotate(
        bid_count=Count("bids"),
        highest_bid=Max("bids__amount"),
    )
    participants = list(participants)
    participants_by_slot = {
        participant.slot_number: participant for participant in participants
    }
    seat_count = max(35, max(participants_by_slot, default=0))
    return render(
        request,
        "auction/live_auction.html",
        {
            "event": event,
            "state": state,
            "winner": (
                event.current_bidder
                if state == "ended" and event.current_bidder
                else None
            ),
            "current_bid_display": format_money(event.current_bid),
            "next_minimum_bid_display": format_money(event.next_minimum_bid),
            "opening_bid_display": format_money(event.opening_bid),
            "participants": participants,
            "bidder_seats": [
                {
                    "slot_number": slot_number,
                    "participant": participants_by_slot.get(slot_number),
                }
                for slot_number in range(1, seat_count + 1)
            ],
            "bids": event.bids.all()[:10],
        },
    )


@require_GET
def auction_status(request):
    event = get_current_event()
    if event is None:
        return JsonResponse({"error": "No demo auction is available."}, status=404)

    state = event_state(event)
    participants = event.participants.annotate(
        bid_count=Count("bids"),
        highest_bid=Max("bids__amount"),
    )
    recent_bids = [
        {
            "bidder_name": bid.bidder_name,
            "amount": format_money(bid.amount),
            "created_at": timezone.localtime(bid.created_at)
            .strftime("%b %d, %I:%M:%S %p")
            .replace(" 0", " "),
        }
        for bid in event.bids.all()[:10]
    ]
    return JsonResponse(
        {
            "title": event.title,
            "state": event_state(event),
            "current_bid": format_money(event.current_bid),
            "next_minimum_bid": format_money(event.next_minimum_bid),
            "minimum_increment": format_money(event.minimum_increment),
            "current_bidder": event.current_bidder,
            "winner": (
                event.current_bidder
                if state == "ended" and event.current_bidder
                else None
            ),
            "bid_count": event.bids.count(),
            "participant_count": participants.count(),
            "participants": [
                {
                    "slot_number": participant.slot_number,
                    "display_name": participant.display_name,
                    "bid_count": participant.bid_count,
                    "highest_bid": (
                        format_money(participant.highest_bid)
                        if participant.highest_bid is not None
                        else None
                    ),
                    "is_leading": (
                        bool(event.current_bidder)
                        and participant.display_name == event.current_bidder
                    ),
                }
                for participant in participants
            ],
            "ends_at": event.ends_at.isoformat(),
            "starts_at": event.starts_at.isoformat(),
            "recent_bids": recent_bids,
        }
    )


@require_POST
def place_bid(request):
    bidder_name = request.POST.get("bidder_name", "").strip()
    bidder_email = request.POST.get("email", "").strip().casefold()
    raw_amount = request.POST.get("amount", "").strip()
    if not bidder_name or len(bidder_name) > 60:
        return JsonResponse(
            {"error": "Enter a display name (up to 60 characters)."}, status=400
        )
    if not bidder_email:
        return JsonResponse({"error": "Enter your email address."}, status=400)
    try:
        validate_email(bidder_email)
    except ValidationError:
        return JsonResponse({"error": "Enter a valid email address."}, status=400)
    if not re.fullmatch(r"\d{1,10}(?:\.\d{1,2})?", raw_amount):
        return JsonResponse(
            {"error": "Enter a valid bid amount with up to two decimal places."},
            status=400,
        )
    try:
        amount = Decimal(raw_amount).quantize(Decimal("0.01"))
    except InvalidOperation:
        return JsonResponse({"error": "Enter a valid bid amount."}, status=400)

    with transaction.atomic():
        now = timezone.now()
        event = (
            AuctionEvent.objects.select_for_update()
            .filter(starts_at__lte=now, ends_at__gt=now)
            .order_by("ends_at")
            .first()
        )
        if event is None:
            event = (
                AuctionEvent.objects.select_for_update()
                .filter(starts_at__gt=now)
                .order_by("starts_at")
                .first()
            )
        if event is None:
            event = (
                AuctionEvent.objects.select_for_update()
                .order_by("-starts_at")
                .first()
            )
        if event is None:
            return JsonResponse(
                {"error": "No demo auction is available."}, status=404
            )
        state = event_state(event)
        if state != "live":
            message = (
                "This auction has not started yet."
                if state == "scheduled"
                else "This auction has ended."
            )
            return JsonResponse({"error": message, "state": state}, status=409)

        minimum_bid = event.next_minimum_bid
        if amount < minimum_bid:
            return JsonResponse(
                {
                    "error": f"The next minimum bid is {format_money(minimum_bid)}.",
                    "next_minimum_bid": format_money(minimum_bid),
                },
                status=400,
            )

        bidder = event.participants.filter(email__iexact=bidder_email).first()
        if bidder and bidder.display_name != bidder_name:
            return JsonResponse(
                {
                    "error": (
                        "This email is already linked to another bidder name "
                        "for this auction."
                    )
                },
                status=409,
            )
        if bidder is None:
            bidder = event.participants.filter(display_name=bidder_name).first()
            if bidder is not None:
                return JsonResponse(
                    {
                        "error": (
                            "That bidder name is already in use. Choose another "
                            "name or use the email linked to it."
                        )
                    },
                    status=409,
                )
        if bidder is None:
            latest_slot = event.participants.aggregate(
                latest_slot=Max("slot_number")
            )["latest_slot"]
            bidder = event.participants.create(
                display_name=bidder_name,
                email=bidder_email,
                slot_number=(latest_slot or 0) + 1,
            )

        AuctionBid.objects.create(
            event=event,
            bidder=bidder,
            bidder_name=bidder_name,
            amount=amount,
        )
        event.current_bid = amount
        event.current_bidder = bidder_name
        event.save(update_fields=["current_bid", "current_bidder"])

    return JsonResponse(
        {
            "accepted": True,
            "message": "Your bid is leading.",
            "current_bid": format_money(amount),
            "next_minimum_bid": format_money(amount + event.minimum_increment),
        },
        status=201,
    )


def landing_page(request, page_key):
    page = PAGE_CONTENT[page_key]
    query = request.GET.get("q", "").strip()
    artworks = ARTWORKS
    if query:
        artworks = [
            artwork for artwork in ARTWORKS
            if query.casefold() in " ".join(
                (artwork["title"], artwork["artist"], artwork["category"])
            ).casefold()
        ]
    return render(
        request,
        "auction/landing.html",
        {
            "page": page,
            "artworks": artworks,
            "query": query,
            "live_event": get_live_event_context(),
        },
    )


def auctions(request):
    return landing_page(request, "auctions")


def explore(request):
    return landing_page(request, "explore")


def marketplace(request):
    return landing_page(request, "marketplace")


def sell(request):
    return landing_page(request, "sell")


def about(request):
    return landing_page(request, "about")


def collections(request):
    return landing_page(request, "collections")


def calendar(request):
    return landing_page(request, "calendar")


def private_sales(request):
    return landing_page(request, "private_sales")
