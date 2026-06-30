# GlowBook — Beauty & Wellness Marketplace

A full-stack beauty booking platform with FastAPI backend, static website, and Docker deployment.

---

## Project Structure

```
beauty-cosmetic/
├── glowbook-backend/     # FastAPI backend (API + Admin panel)
└── web-site/             # Static landing page (EN + FA)
```

---

## glowbook-backend

### Stack
- **Python 3.12** + **FastAPI** + **SQLAlchemy 2.0** (async/asyncpg)
- **PostgreSQL 15** — primary database
- **Redis 7** — caching + Celery broker
- **Celery** — async tasks (emails, win-back campaigns)
- **SQLAdmin 0.19** — admin panel at `/admin`
- **Alembic** — database migrations
- **Nginx** — reverse proxy with rate limiting
- **Docker + Docker Compose** — full containerized deployment

### Features
- JWT auth (access + refresh tokens)
- Provider registration & admin approval workflow
- Booking lifecycle (create → confirm → complete → cancel)
- Verified reviews (only completed bookings)
- Gift cards & loyalty points
- B2B listings & staff management
- Celery beat: win-back emails, gift card expiry
- Rate limiting: 30r/m API, 10r/m auth endpoints

### Quick Start

```bash
cd glowbook-backend

# 1. Copy and edit environment file
cp .env.example .env
# Edit .env with your values

# 2. Build and start all services
docker-compose up -d --build

# 3. Run database migrations
docker-compose exec api alembic upgrade head

# 4. Access the services
#    API:        http://localhost/api/v1
#    Admin:      http://localhost/admin
#    Flower:     http://localhost/flower  (internal only)
```

### Environment Variables (.env)

```env
# Database
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_USER=glowbook
POSTGRES_PASSWORD=your_strong_password
POSTGRES_DB=glowbook_db

# Security
JWT_SECRET_KEY=your_jwt_secret_64chars
ADMIN_SECRET_KEY=your_admin_secret_key
APP_SECRET_KEY=your_app_secret_key

# Admin user (created on first startup)
FIRST_ADMIN_EMAIL=admin@yourdomain.com
FIRST_ADMIN_PASSWORD=Admin@Secure123!

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=your_redis_password

# CORS (comma-separated)
ALLOWED_ORIGINS=http://localhost:3000,https://yourdomain.com

# Email (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your@gmail.com
SMTP_PASSWORD=your_app_password
EMAIL_FROM=noreply@yourdomain.com

# App
APP_DEBUG=false
PLATFORM_COMMISSION_RATE=0.1
```

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/logout` | Logout |
| GET  | `/api/v1/auth/me` | Current user profile |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET  | `/api/v1/providers` | Search providers |
| POST | `/api/v1/providers` | Create provider profile |
| GET  | `/api/v1/providers/me` | My provider profile |
| POST | `/api/v1/bookings` | Create booking |
| GET  | `/api/v1/bookings` | List my bookings |
| POST | `/api/v1/reviews` | Submit review |
| GET  | `/api/v1/admin/dashboard` | Admin dashboard stats |

### Admin Panel

URL: `http://localhost/admin`  
Login with the `FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD` credentials.

**Provider approval workflow:**
1. Provider registers via `/pages/provider-register.html`
2. Account created with `status=pending`, `is_active=false`
3. Admin goes to Providers list → selects provider → Actions → **Approve**
4. Provider `status=verified`, `is_active=true` → can login and appears in search

### Services (Docker Compose)

| Service | Port | Description |
|---------|------|-------------|
| nginx | 80 | Reverse proxy |
| api | 8000 (internal) | FastAPI app |
| db | 5432 (internal) | PostgreSQL |
| redis | 6379 (internal) | Redis |
| celery | — | Celery worker |
| celery-beat | — | Celery scheduler |
| flower | 5555 (internal) | Celery monitor |

---

## web-site

Static landing page with English and Farsi versions.

### Pages
- `/index.html` — Homepage (EN)
- `/index-fa.html` — Homepage (FA)
- `/pages/auth.html` — Login / Register
- `/pages/provider-register.html` — Provider registration (2-step form, FA)
- `/pages/for-business.html` — For Business (EN)
- `/pages/for-business-fa.html` — For Business (FA)

### Quick Start

```bash
cd web-site
docker-compose up -d

# Access at: http://localhost:3000
```

### Provider Registration Flow
1. Fill Step 1: name, phone, address, city, type, licenses
2. Fill Step 2: select services (10 categories), email, password
3. Account created with `pending` status
4. Wait for admin approval before logging in

### Service Categories
`hair_styling` · `makeup` · `nail_services` · `eyebrow_lash` · `skincare` · `massage` · `hair_removal` · `permanent_makeup` · `bridal_makeup` · `hair_color`

---

## Database Schema (Key Tables)

```
users          — accounts (consumer / provider / admin)
providers      — provider profiles (pending→verified→rejected)
services       — individual services offered by providers
bookings       — booking lifecycle
reviews        — verified reviews (completed bookings only)
gift_cards     — gift cards with circular FK to bookings
memberships    — membership plans
staff          — provider staff members
audit_logs     — admin action trail
b2b_listings   — B2B job/internship listings
```

---

## Development Notes

- **Circular FK**: `gift_cards.redeemed_by_booking_id ↔ bookings.gift_card_id`  
  Resolved in Alembic by creating `gift_cards` table first without the FK, then adding it with `op.create_foreign_key()` after `bookings` exists.

- **bcrypt compatibility**: Uses `passlib==1.7.4` + `bcrypt==3.2.2` (bcrypt 4.x breaks passlib's internal API)

- **Pydantic v2 + BaseSettings**: Redis URL and CORS origins use plain methods (not `@property`) to avoid Pydantic v2 descriptor conflicts.

- **SQLAdmin async auth**: `AdminAuth.login()` uses `AsyncSessionLocal` instead of sync `create_engine` (asyncpg only — no psycopg2 installed).

---

## License

MIT
