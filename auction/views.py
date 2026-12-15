import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import AuctionBid, AuctionEvent, HeritageArtwork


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
        "description": "Ashley works with families to source traditional artworks and treasured objects carried across generations. Before a work is selected for auction, independent specialist agencies help review its provenance, condition, valuation and certification.",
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
    artworks = HeritageArtwork.objects.filter(
        certification_status=HeritageArtwork.CertificationStatus.CERTIFIED
    ).select_related("auction_event")
    return render(
        request,
        "auction/home.html",
        {"artworks": artworks, "live_event": get_live_event_context()},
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


def get_current_event(event_slug=None):
    if event_slug:
        return AuctionEvent.objects.filter(slug=event_slug).first()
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
    event = get_current_event(request.GET.get("event", "").strip() or None)
    if event is None:
        return render(request, "auction/no_live_auction.html", status=404)
    return render(
        request,
        "auction/live_auction.html",
        build_live_auction_context(event),
    )


def build_live_auction_context(event, admin_preview=False):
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
    if len(participants_by_slot) >= seat_count:
        seat_count += 1
    return {
        "event": event,
        "state": state,
        "admin_preview": admin_preview,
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
    }


@require_GET
def auction_status(request):
    event = get_current_event(request.GET.get("event", "").strip() or None)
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
    raw_slot_number = request.POST.get("slot_number", "").strip()
    if not re.fullmatch(r"[1-9]\d{0,5}", raw_slot_number):
        return JsonResponse(
            {"error": "Choose an available seat before bidding."}, status=400
        )
    slot_number = int(raw_slot_number)
    if not re.fullmatch(r"\d{1,10}(?:\.\d{1,2})?", raw_amount):
        return JsonResponse(
            {"error": "Enter a valid bid amount with up to two decimal places."},
            status=400,
        )
    try:
        amount = Decimal(raw_amount).quantize(Decimal("0.01"))
    except InvalidOperation:
        return JsonResponse({"error": "Enter a valid bid amount."}, status=400)

    event_slug = request.POST.get("event_slug", "").strip()
    event = None
    try:
        with transaction.atomic():
            if event_slug:
                event = (
                    AuctionEvent.objects.select_for_update()
                    .filter(slug=event_slug)
                    .first()
                )
            else:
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
                    {"error": "No auction is available for this event."},
                    status=404,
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
            if bidder and bidder.slot_number != slot_number:
                return JsonResponse(
                    {
                        "error": (
                            f"Your bidder account is assigned to seat "
                            f"#{bidder.slot_number:02d}."
                        )
                    },
                    status=409,
                )
            if bidder is None:
                bidder = event.participants.filter(
                    display_name=bidder_name
                ).first()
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
            occupied_seats = set(
                event.participants.values_list("slot_number", flat=True)
            )
            seat_count = max(35, max(occupied_seats, default=0))
            if len(occupied_seats) >= seat_count:
                seat_count += 1
            if slot_number > seat_count:
                return JsonResponse(
                    {"error": "Choose a seat shown on the bidder board."},
                    status=400,
                )
            seat_owner = event.participants.filter(
                slot_number=slot_number
            ).first()
            if bidder is None and seat_owner is not None:
                return JsonResponse(
                    {
                        "error": (
                            "That seat has already been taken. Choose an available "
                            "seat."
                        )
                    },
                    status=409,
                )
            if bidder is None:
                bidder = event.participants.create(
                    display_name=bidder_name,
                    email=bidder_email,
                    slot_number=slot_number,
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
    except IntegrityError:
        if event and event.participants.filter(email__iexact=bidder_email).exists():
            return JsonResponse(
                {
                    "error": (
                        "Your bidder registration was just created. Refresh the "
                        "board and retry from your assigned seat."
                    )
                },
                status=409,
            )
        if event and event.participants.filter(display_name=bidder_name).exists():
            return JsonResponse(
                {
                    "error": (
                        "That bidder name was just registered. Refresh the board "
                        "before retrying."
                    )
                },
                status=409,
            )
        if event and event.participants.filter(slot_number=slot_number).exists():
            return JsonResponse(
                {
                    "error": (
                        "That seat was just taken. Choose another available seat."
                    )
                },
                status=409,
            )
        raise

    return JsonResponse(
        {
            "accepted": True,
            "message": "Your bid is leading.",
            "current_bid": format_money(amount),
            "next_minimum_bid": format_money(amount + event.minimum_increment),
            "slot_number": slot_number,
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
    query = request.GET.get("q", "").strip()
    artworks = HeritageArtwork.objects.filter(
        certification_status=HeritageArtwork.CertificationStatus.CERTIFIED
    ).select_related("auction_event")
    if query:
        artworks = artworks.filter(
            Q(title__icontains=query)
            | Q(category__icontains=query)
            | Q(culture_or_region__icontains=query)
            | Q(materials__icontains=query)
        )
    return render(
        request,
        "auction/heritage_collection.html",
        {"artworks": artworks, "query": query},
    )


@require_GET
def artwork_detail(request, slug):
    artwork = get_object_or_404(
        HeritageArtwork.objects.filter(
            certification_status=HeritageArtwork.CertificationStatus.CERTIFIED
        ).select_related("auction_event").prefetch_related("gallery_images"),
        slug=slug,
    )
    return render(
        request,
        "auction/heritage_artwork_detail.html",
        {"artwork": artwork},
    )


def calendar(request):
    return landing_page(request, "calendar")


def private_sales(request):
    return landing_page(request, "private_sales")
