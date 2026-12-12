# Art With Ashley

A responsive, server-rendered Django site for an online art auction house.

## Run locally

```powershell
py -m pip install -r requirements.txt
py manage.py runserver
```

Open `http://127.0.0.1:8000/`. The navigation includes the home page, auctions, art discovery, marketplace, seller information, about, collections, auction calendar, and private sales. The supplied reference image's artwork and auction scenes are included as local image crops in `static/images/`.

## Live auction demo

Open `/live-auction/` to join the seeded African Heritage Portrait demo auction. It starts at $48,500, requires a $1,500 minimum increment, and refreshes the ordered bidder grid and auction status every two seconds. The highest bidder's slot is highlighted; when the countdown ends, bidding closes and the winner is announced in their slot. Enter a display name to place a demo bid; no payment is collected and identities are not verified. An artwork video can be configured through the event's optional direct video URL; until one is supplied, the page shows a video placeholder. The demo event and opening bid are created by the auction data migration.

## Railway deployment

Railway uses the start command in `railway.toml`. Set `DJANGO_SECRET_KEY` in the Railway service variables before deploying; production startup fails explicitly if it is missing. The service uses SQLite for Django migrations and WhiteNoise to serve collected static files.
