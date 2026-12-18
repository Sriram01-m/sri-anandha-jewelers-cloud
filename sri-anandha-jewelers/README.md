# Sri Anandha Jewelers — Virtual Jewelry Exhibition & Online Store

A full-stack **Flask + Amazon DynamoDB (`boto3`) + AWS EC2 + IAM RBAC** web application dedicated to traditional **South Indian bridal jewelry** (Temple Nakshi, Nagercoil Kemp, Thanjavur Kasu Mala, Chettinad Manga Mala, Madurai Oddiyanam, Netti Chutti, and Mysuru Vanki).

---

## Core Capabilities

- **Virtual Jewelry Exhibition Hall (`/exhibition`)**: Four curated regional pavilions (*Garbhagriha Temple Heritage*, *Kaveri Delta Bridal Trousseau*, *Chettinad & Mysuru Royal Court*, *Sacred Ear & Head Ornaments*) with interactive Curator Provenance Plaques and 1.85x Loupe zoom inspection (`/jewelry/<item_id>`).
- **Bridal Trousseau Pairing Studio (`/bridal-studio`)**: Interactive multi-tier ensemble builder (Headpiece, Collar/Kasu Mala, Haram, Jhumkas, Oddiyanam, Vanki/Bangles) with live gold weight & valuation calculation and one-click Add Ensemble to Bag.
- **Patron Authentication & RBAC (`/auth/*`, `/admin`)**:
  - Salted PBKDF2-HMAC-SHA256 (`pbkdf2:sha256:600000`) password hashing.
  - Per-session HMAC-SHA256 CSRF protection & hardened `HttpOnly` / `SameSite=Lax` cookies.
  - Role-Based Access Control separating `customer` patrons from `admin` Exhibition Curators (`/admin` console for catalog management & order fulfillment).
- **Wishlist & Shopping Bag (`/wishlist`, `/cart`, `/checkout`)**:
  - Persisted in DynamoDB (`SriAnandha_Wishlists`, `SriAnandha_Carts`).
  - Transparent Indian pricing breakdown: 22K Gold value, artisan making charges, single-use Heritage Quiz coupon discount, 3% GST, and complimentary insured vault transit above ₹1,50,000.
  - Atomic stock decrement (`ConditionExpression: stock_count >= :qty`) and single-use coupon lock (`is_used = False`) during checkout.
- **Traditional Heritage Quiz & Coupon Engine (`/quiz`)**:
  - 7-question South Indian bridal jewelry quiz grading answers server-side, persisting `QuizAttempts`, and minting unique user-bound coupons (`ANANDHA12-*`, `ANANDHA8-*`, `ANANDHA5-*`) directly in DynamoDB.

---

## Amazon DynamoDB Schema (`boto3`)

Provisioned via `infra/create_tables.py` or `infra/cloudformation.yaml`:

| Table | Partition Key | Sort Key | Global Secondary Index (GSI) |
| :--- | :--- | :--- | :--- |
| `SriAnandha_Users` | `user_id` (S) | — | `EmailIndex` (`email`) |
| `SriAnandha_Jewelry` | `item_id` (S) | — | `CategoryIndex` (`category`, `price_inr`) |
| `SriAnandha_Wishlists` | `user_id` (S) | `item_id` (S) | — |
| `SriAnandha_Carts` | `user_id` (S) | `item_id` (S) | — |
| `SriAnandha_Coupons` | `coupon_code` (S) | — | `UserCouponsIndex` (`user_id`, `created_at`) |
| `SriAnandha_Orders` | `order_id` (S) | — | `UserOrdersIndex` (`user_id`, `created_at`) |
| `SriAnandha_QuizAttempts` | `attempt_id` (S) | — | `UserQuizIndex` (`user_id`, `created_at`) |

---

## AWS IAM Role-Based Access Control & EC2 Deployment

1. **Zero Static AWS Credentials**: On AWS EC2, `boto3` automatically retrieves short-lived STS credentials from the attached **EC2 Instance Profile** (`SriAnandhaEC2InstanceProfile` -> `SriAnandhaEC2AppRole`).
2. **Least-Privilege Policy**: `infra/iam-dynamodb-policy.json` grants only `GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`, `BatchWriteItem`, `Query`, `Scan`, and `DescribeTable` strictly scoped to `table/SriAnandha_*` and `table/SriAnandha_*/index/*`.
3. **One-Command CloudFormation Stack**: `infra/cloudformation.yaml` provisions all 7 DynamoDB tables (with Point-in-Time Recovery), the IAM Role/Instance Profile, Security Group, and Amazon Linux 2023 EC2 instance.
4. **EC2 Runtime Stack**: `deploy/ec2-setup.sh`, `deploy/sri-anandha.service` (Gunicorn on `127.0.0.1:8000`), and `deploy/nginx.conf` (Nginx reverse proxy with static caching & security headers).

---

## Quick Start (Local Development)

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Seed catalog and curator admin account
python infra\seed_data.py

# 3. Run the application
python run.py
```

Open `http://127.0.0.1:5000`.
- Default seeded Curator (`admin`) account (override via `.env` before deploying): `curator@srianandhajewelers.com` / `ChangeMe!Curator2026`.
- Health check endpoint: `GET /health`.

## Running the Automated Test Suite (`pytest` + `moto` AWS DynamoDB)

```powershell
.\.venv\Scripts\pytest.exe -v
```
