from django.shortcuts import render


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
    return render(request, "auction/home.html", {"artworks": ARTWORKS})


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
        {"page": page, "artworks": artworks, "query": query},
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
