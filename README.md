# Art With Ashley

A responsive, server-rendered Django site for an online art auction house.

## Run locally

```powershell
py -m pip install -r requirements.txt
py manage.py runserver
```

Open `http://127.0.0.1:8000/`. The navigation includes the home page, auctions, art discovery, marketplace, seller information, about, collections, auction calendar, and private sales. The supplied reference image's artwork and auction scenes are included as local image crops in `static/images/`.

## Railway deployment

Railway uses the start command in `railway.toml`. Set `DJANGO_SECRET_KEY` in the Railway service variables before deploying; production startup fails explicitly if it is missing. The service uses SQLite for Django migrations and WhiteNoise to serve collected static files.
