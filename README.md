# Kigali Market

> Project #63 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A Flask + SQLite storefront: browse products, add to a session cart, check out, decrement stock and keep an order history.

## Features

- Product catalogue with category filter and stock badges
- Session cart with quantity controls and live totals
- Checkout creates an order, order items and decrements stock in one transaction
- Stock is checked server-side, so the cart cannot over-sell
- Order history and order detail pages

## Run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Data is stored in `app.db` (SQLite) next to the code.

## Routes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Dashboard |
| GET | `/t/products/` | List Products |
| GET/POST | `/t/products/new` | Create Product |
| GET/POST | `/t/products/<id>/edit` | Edit Product |
| POST | `/t/products/<id>/delete` | Delete Product |
| GET | `/t/orders/` | List Orders |
| GET/POST | `/t/orders/new` | Create Order |
| GET/POST | `/t/orders/<id>/edit` | Edit Order |
| POST | `/t/orders/<id>/delete` | Delete Order |
| GET | `/t/order_items/` | List Order items |
| GET/POST | `/t/order_items/new` | Create Order item |
| GET/POST | `/t/order_items/<id>/edit` | Edit Order item |
| POST | `/t/order_items/<id>/delete` | Delete Order item |
| GET | `/shop` | Storefront |
| GET | `/cart` | Cart |
| POST | `/cart/add/<id>` | Add item |
| POST | `/checkout` | Place order |
| GET | `/orders/<id>` | Order detail |

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `app.py` | App spec, custom routes and business rules |
| `kit.py` | Shared dashboard, CRUD screens, validation and UI |
| `test_app.py` | Tests |
| `requirements.txt` | Flask |

## How it works

The cart lives in the signed Flask session as `{product_id: quantity}`. `/checkout` re-reads every product from SQLite, rejects missing stock, writes the order and items, then updates stock. Because the server validates at checkout, editing the session or the HTML cannot create an invalid order.

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 4: Full Stack & Impact.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/ecommerce-store)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t ecommerce-store .
docker run -p 8000:8000 -e PORT=8000 ecommerce-store
```
