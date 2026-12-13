# ShopFlow

ShopFlow is a small e-commerce order-management API used as a realistic
pull-request analysys test repository. It uses FastAPI, SQLAlchemy, and SQLite.
All payment behavior is simulated; do not send real payment or customer data.

## Windows PowerShell setup

```powershell
cd "E:\Major Project\test1\ShopFlow"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --env-file .env
```

Open `http://127.0.0.1:8000/docs` for the API documentation. The API creates
its local SQLite database on startup.

Product names are trimmed and repeated spaces are collapsed consistently when
submitted through the API or assigned to a product model.

Run tests with `python -m pytest`. The seeded admin is `admin@shopflow.test`
with password `admin-demo-password`; this is development-only seed data.
Register a normal user through `POST /auth/register`, sign in with
`POST /auth/login`, then send its bearer token to authenticated endpoints.
Set `SHOPFLOW_ADMIN_PASSWORD` before startup to change the local seeded admin
password. Never expose this demo configuration publicly.

## Coupons

Admins can create percentage or fixed-amount coupons with optional UTC expiry
and redemption limits using `POST /coupons`. Customers apply a coupon by
including `{"coupon_code": "SAVE10"}` in `POST /orders`; checkout records the
discount and exposes the subtotal, discount, and coupon code in order and
invoice responses. Fixed discounts are capped at the cart subtotal, and a
100% percentage discount creates a free order without a payment charge.

## Repository scenarios

This repository includes twelve independent scenario branches and fixtures.
See [evaluation/README.md](evaluation/README.md). Useful commands:

```powershell
.\scripts\list-scenarios.ps1
git branch --list "pr-*"
git diff baseline pr-05-inventory-regression
.\scripts\checkout-scenario.ps1 PR-05
.\scripts\export-scenario.ps1 PR-05
.\scripts\reset-baseline.ps1
python scripts\validate_fixtures.py
```

Reset is deliberately limited to checking out the local `baseline` branch;
it does not delete files or affect another repository. Scenario scripts only
operate after verifying that their own directory is the ShopFlow Git root.
