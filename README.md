# Django Marketplace

A multi-vendor marketplace built with Django. Users can open a shop, sell products and buy from other sellers using an internal wallet.

## Features

- Sign in with an email one-time code or with Google
- Shops, products and categories
- Shopping cart and order workflow
- Internal wallet with deposits and withdrawals
- Product reviews from buyers who received the item

## Tech stack

- Python 3.12+
- Django 6.0
- django-allauth (Google OAuth)
- SQLite

## Getting started

```bash
git clone https://github.com/node-admin-ff/Django-marketplace.git
cd Django-marketplace

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env           # Windows: copy .env.example .env
```

Edit `.env`:

| Variable | Description |
|---|---|
| `SECRET_KEY` | A long random string |
| `DEBUG` | `True` for local development |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |

Then run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/. The admin panel is at `/admin/`.

Emails are not actually sent: one-time codes are printed in the terminal running the server.

## Maintenance

Remove unverified accounts older than 24 hours (accounts with a shop or reviews, and staff, are kept):

```bash
python manage.py cleanup_unverified
```

## Project status

This is a learning project and is **not production-ready**. Deposits do not use a real payment provider.

