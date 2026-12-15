# Art With Ashley

A responsive, server-rendered Django site for an online art auction house.

## Run locally

```powershell
$env:DJANGO_DEBUG = "1"
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py runserver
```

Open `http://127.0.0.1:8000/`. The navigation includes the home page, auctions, art discovery, marketplace, seller information, about, collections, auction calendar, and private sales. The supplied reference image's artwork and auction scenes are included as local image crops in `static/images/`.

## Heritage collection

Staff manage family-held artworks and cultural objects in Django Admin under **Heritage artworks**. Add the primary image and any gallery-image URLs, description, family provenance, cultural or regional details, materials, and estimate. Records start **Under review** and do not appear on the public homepage or collection until staff approve them as **Certified for sale**.

Before approving a record, staff must enter the certifying agency and certification date. Public detail pages display the agency, date, optional certificate reference, provenance statement, and image gallery. A certified record can optionally be linked to an auction event; its detail page then links to that live auction. The public listing is an administrative publishing workflow and does not itself verify ownership, provenance, authenticity, or legal eligibility—those checks must be completed with qualified specialists before approval.

Artwork and gallery images currently use publicly reachable URLs; persistent media storage is not configured for uploads.

## Live auction

Open `/live-auction/` to view the current or next scheduled auction. The page follows the 35-seat reference layout, shows artwork details and bid history, and refreshes the live price and leading seat every two seconds. Bidders select an available numbered seat, enter a display name and contact email, then choose a suggested amount or enter a higher custom amount. A bidder keeps the same seat for later bids; the leading seat turns green, and the winner is announced when bidding closes.

### Staff administration

After running migrations, create an administrator with `py manage.py createsuperuser` and sign in at `/admin/`. Staff can create and schedule auction lots, enter the opening amount and minimum increment, and set the description plus publicly accessible artwork-image and video URLs. Open an event's **Live preview** from the admin event list or editor to see its bidder-facing board update in real time; bidding is disabled in this preview. For a new lot, its current amount starts at the configured opening bid. Bidder emails are private to the admin and are not included in public auction status. Staff follow up with the winner manually about verification, payment, and shipping; the site does not send emails or process payments.

Media is configured by URL for now. File uploads require persistent media storage to be configured for Railway before they can be safely enabled. The seeded African Heritage Portrait lot remains available as an example.

## Railway deployment

Railpack uses `railpack.json` to run database migrations and collect static files before starting Gunicorn. Set `DJANGO_SECRET_KEY` in the Railway service variables before deploying; production startup fails explicitly if it is missing. The service uses SQLite for Django migrations and WhiteNoise to serve collected static files.
