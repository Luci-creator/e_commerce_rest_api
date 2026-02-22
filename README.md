# 🛒 E-Commerce REST API

A full-featured e-commerce backend API built with **Flask** and **PostgreSQL**.

## Features

- 🔐 **Authentication** — JWT-based auth with register, login, refresh tokens
- 📦 **Products** — CRUD, search, filtering, pagination, reviews
- 🗂️ **Categories** — Hierarchical categories with parent/child support
- 🛒 **Cart** — Persistent cart with stock validation
- 📋 **Orders** — Full order lifecycle management
- 💳 **Coupons** — Percentage and fixed discount coupons
- ❤️ **Wishlist** — Save products for later
- 📍 **Addresses** — Multiple shipping addresses per user
- 👮 **Admin** — Role-based access control

---

## Quick Start

### 1. Setup environment

```bash
cd ecommerce_api
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your database credentials
```

### 2. Create PostgreSQL database

```sql
CREATE DATABASE ecommerce_db;
```

### 3. Initialize and seed database

```bash
python app.py           # Creates tables on first run
python seed.py          # Populate sample data
```

### 4. Run the server

```bash
python app.py
# API available at http://localhost:5000
```

---

## API Endpoints

### 🔐 Auth — `/api/auth`

| Method | Endpoint           | Description          | Auth |
|--------|--------------------|----------------------|------|
| POST   | `/register`        | Register new user    | ❌   |
| POST   | `/login`           | Login, get tokens    | ❌   |
| POST   | `/refresh`         | Refresh access token | 🔄 refresh |
| GET    | `/profile`         | Get my profile       | ✅   |
| PUT    | `/profile`         | Update my profile    | ✅   |
| POST   | `/change-password` | Change password      | ✅   |

### 📦 Products — `/api/products`

| Method | Endpoint                      | Description              | Auth    |
|--------|-------------------------------|--------------------------|---------|
| GET    | `/`                           | List products (filterable)| ❌     |
| GET    | `/<id>`                       | Get product by ID         | ❌     |
| GET    | `/<slug>`                     | Get product by slug       | ❌     |
| POST   | `/`                           | Create product            | 👮 admin |
| PUT    | `/<id>`                       | Update product            | 👮 admin |
| DELETE | `/<id>`                       | Deactivate product        | 👮 admin |
| GET    | `/<id>/reviews`               | Get product reviews       | ❌     |
| POST   | `/<id>/reviews`               | Add review                | ✅     |

**Query params for listing:** `page`, `per_page`, `category_id`, `search`, `min_price`, `max_price`, `featured`, `sort_by` (price/name/created_at), `order` (asc/desc)

### 🗂️ Categories — `/api/categories`

| Method | Endpoint   | Description        | Auth     |
|--------|------------|--------------------|----------|
| GET    | `/`        | List categories    | ❌       |
| GET    | `/<id>`    | Get category       | ❌       |
| POST   | `/`        | Create category    | 👮 admin |
| PUT    | `/<id>`    | Update category    | 👮 admin |
| DELETE | `/<id>`    | Deactivate category| 👮 admin |

### 🛒 Cart — `/api/cart`

| Method | Endpoint        | Description           | Auth |
|--------|-----------------|-----------------------|------|
| GET    | `/`             | Get my cart           | ✅   |
| POST   | `/items`        | Add item to cart      | ✅   |
| PUT    | `/items/<id>`   | Update item quantity  | ✅   |
| DELETE | `/items/<id>`   | Remove item from cart | ✅   |
| DELETE | `/clear`        | Clear entire cart     | ✅   |

### 📋 Orders — `/api/orders`

| Method | Endpoint              | Description             | Auth     |
|--------|-----------------------|-------------------------|----------|
| GET    | `/`                   | List my orders          | ✅       |
| POST   | `/`                   | Create order from cart  | ✅       |
| GET    | `/<id>`               | Get order details       | ✅       |
| POST   | `/<id>/cancel`        | Cancel an order         | ✅       |
| PUT    | `/<id>/status`        | Update order status     | 👮 admin |
| GET    | `/admin/all`          | List all orders         | 👮 admin |

### 🎟️ Coupons — `/api/coupons`

| Method | Endpoint        | Description      | Auth     |
|--------|-----------------|------------------|----------|
| POST   | `/validate`     | Validate coupon  | ✅       |
| GET    | `/`             | List coupons     | 👮 admin |
| POST   | `/`             | Create coupon    | 👮 admin |
| DELETE | `/<id>`         | Deactivate coupon| 👮 admin |

### ❤️ Wishlist — `/api/wishlist`

| Method | Endpoint   | Description          | Auth |
|--------|------------|----------------------|------|
| GET    | `/`        | Get my wishlist      | ✅   |
| POST   | `/`        | Add to wishlist      | ✅   |
| DELETE | `/<id>`    | Remove from wishlist | ✅   |

### 📍 Addresses — `/api/addresses`

| Method | Endpoint   | Description        | Auth |
|--------|------------|--------------------|------|
| GET    | `/`        | List my addresses  | ✅   |
| POST   | `/`        | Add address        | ✅   |
| PUT    | `/<id>`    | Update address     | ✅   |
| DELETE | `/<id>`    | Delete address     | ✅   |

---

## Sample Requests

### Register
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"pass123","first_name":"Jane","last_name":"Smith"}'
```

### Search Products
```bash
curl "http://localhost:5000/api/products?search=headphones&min_price=50&sort_by=price&order=asc"
```

### Add to Cart (with token)
```bash
curl -X POST http://localhost:5000/api/cart/items \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{"product_id": 1, "quantity": 2}'
```

### Place Order
```bash
curl -X POST http://localhost:5000/api/orders \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "shipping_address": {
      "street": "123 Main St", "city": "Nairobi",
      "state": "Nairobi County", "country": "Kenya", "postal_code": "00100"
    },
    "payment_method": "mpesa",
    "coupon_code": "SAVE10"
  }'
```

---

## Order Statuses
`pending` → `confirmed` → `processing` → `shipped` → `delivered`
Can also be: `cancelled`, `refunded`

## Environment Variables

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Flask secret key |
| `JWT_SECRET_KEY` | JWT signing key |
| `DATABASE_URL` | PostgreSQL connection string |
| `FLASK_ENV` | `development` or `production` |

---

## Project Structure

```
ecommerce_api/
├── app.py          # App factory & entry point
├── config.py       # Configuration classes
├── extensions.py   # Flask extensions
├── models.py       # SQLAlchemy models
├── seed.py         # Database seeding script
├── requirements.txt
├── .env.example
└── routes/
    ├── auth.py     # Authentication routes
    ├── products.py # Products & reviews
    ├── cart.py     # Cart management
    ├── orders.py   # Order management
    └── misc.py     # Categories, coupons, wishlist, addresses
```
