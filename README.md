[🇧🇷 Português](README.pt-BR.md) · 🇺🇸 English

# 🏅 Sport Agora

**A platform to find, organize and sign up for sports events.**
Football, volleyball, running, basketball and more: search for events near you, book tickets (free or paid), get in at the gate with a QR code and organize your own events.

> Portfolio project: a complete rewrite of an older system. FastAPI + PostgreSQL backend, Vue 3 + Tailwind frontend, deployed with Docker + Caddy (automatic HTTPS) on AWS.
>
> **Live:** https://sportagora-cerri.duckdns.org
> Payments run in **test mode** (no real money is charged) and demo events are clearly labeled as such.
>
> The app UI is available in Portuguese, English and Spanish. The screenshots below show the Portuguese UI, and the guides in `docs/` are in Portuguese.

![Sport Agora home page](docs/screenshots/01-home.png)

---

## Table of contents
1. [What the site does](#what-the-site-does)
   - [Screens](#screens)
2. [Stack and architecture](#stack-and-architecture)
3. [Running locally](#running-locally)
4. [Environment variables](#environment-variables)
5. [Features in detail](#features-in-detail)
6. [Payments](#payments)
7. [Security and privacy (LGPD)](#security-and-privacy-lgpd)
8. [Tests and quality](#tests-and-quality)
9. [Deploy and operations](#deploy-and-operations)
10. [Folder structure](#folder-structure)
11. [What was verified and what was not](#what-was-verified-and-what-was-not)
12. [Roadmap](#roadmap)
13. [License](#license)

---

## What the site does

| Who | What they can do |
|---|---|
| **Visitor** | Browse and filter events (sport, city, state, name), open the event page, use the **Pratique** map, read the Terms and Privacy pages |
| **Participant** | Sign up (accepting the terms), confirm e-mail, book a ticket (also **as a group** or **transfer** it to someone else), pay, see the **QR code**, request a refund, join the **waitlist**, favorite events, follow organizers, save searches, ask questions on an event, post photos, earn **badges** and **refer-a-friend** credit, receive notifications (site, e-mail and push), report content, download or delete their own data |
| **Organizer** | Create/edit/**clone** events with a banner, several ticket types and **price tiers**, coupons, recurring events, sponsors and results; see attendees and **export CSV**; **check in** at the gate (QR, code or **offline**); approve gallery photos; answer questions; refund; follow the dashboard and payouts; choose a **plan** |
| **Admin** | Dashboard with metrics, users, events, sports (and **sport suggestions**), **reports**, suggested **places**, Pix payouts, **bulk actions** and an **audit log** |
| **Anyone** | The whole site in **Portuguese, English and Spanish**, light/dark mode, installable as an app (PWA) |

### Screens

| | |
|---|---|
| ![Event page](docs/screenshots/02-evento.png) **Event:** tickets, waitlist, map and sharing | ![Pratique](docs/screenshots/03-pratique.png) **Pratique:** map of courts, parks and tracks (OpenStreetMap data) |
| ![Organizer dashboard](docs/screenshots/09-painel-organizador.png) **Organizer dashboard:** registrations, attendance, queue and revenue | ![My tickets](docs/screenshots/13-meus-ingressos.png) **My tickets:** QR code for the gate |
| ![Profile](docs/screenshots/14-meu-perfil.png) **Profile:** participation badges, refer-a-friend, history | ![My events](docs/screenshots/10-meus-eventos.png) **My events:** management for organizers |
| ![Light mode](docs/screenshots/05-home-claro.png) **Light mode** (and dark) | ![English](docs/screenshots/06-home-ingles.png) **Português, English and Español** |

**On mobile:**

![Home and event on mobile](docs/screenshots/07-mobile.png)

## Stack and architecture

```
 browser ──HTTPS──► Caddy ──┬─► /             static frontend (Vue, SPA)
                            ├─► /api/*        FastAPI  ──► PostgreSQL
                            ├─► /uploads/*    image volume
                            └─► /sitemap.xml  API (dynamic)
```

- **API**: FastAPI, SQLAlchemy 2, Alembic (migrations), Pydantic v2, JWT + argon2, httpx.
- **Database**: PostgreSQL (rate limits, the e-mail queue and row locks also use the database, no Redis).
- **Frontend**: Vue 3 + TypeScript, Pinia, Vue Router, Tailwind 4 (semantic tokens, light/dark mode), Leaflet, `qrcode`.
- **Infra**: Docker Compose, Caddy (Let's Encrypt HTTPS, CSP, HSTS), GitHub Actions (CI + deploy), daily backup to S3.
- **API layers**: `routes` (HTTP) → `services` (business rules, no HTTP) → `models`. Services `flush`; routes `commit`.

## Running locally

Requirements: Docker, Python 3.12+, Node 20+.

```powershell
# 1) Database + API + Mailpit (test e-mails at http://localhost:8025)
docker compose up -d

# 2) Frontend (http://localhost:5173, proxies /api -> API)
cd web
npm install
npm run dev
```

Seed with sample data: `docker compose exec api python -m scripts.seed_load --n=200`.

Demo events (past and future, with cover photo and a "test event" notice): `docker compose exec api python -m scripts.seed_demo` (`--reset` recreates, `--clean` removes). Photo credits are in `api/scripts/demo_photos/CREDITS.md`.
E-mails (confirmation, password recovery, notifications) show up in Mailpit.

## Environment variables

Full commented template in [`deploy/.env.example`](deploy/.env.example).

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | signs the JWT tokens (generate with `openssl rand -hex 32`) |
| `DOMAIN` | public domain (Caddy issues the HTTPS certificate) |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | admin account created on startup |
| `SMTP_*`, `MAIL_FROM` | e-mail sending |
| `PAYMENT_PROVIDER` | `fake` (tests) or `mercadopago` |
| `MP_ACCESS_TOKEN` | Mercado Pago credential (`TEST-...` or `APP_USR-...`) |
| `PAYMENT_WEBHOOK_TOKEN` | secret at the end of the webhook URL (registered in the Mercado Pago dashboard) |
| `SENTRY_DSN` | (optional) error monitoring |
| `BACKUP_BUCKET` | S3 bucket for backups |

## Features in detail

### Events and tickets
- Create/edit with banner, sport, dates, address (ZIP code lookup via ViaCEP) and several ticket types.
- Booking with **stock control** (database row lock: never sells more than exists) and **one registration per person per event**.
- **Share** and **Add to calendar** (`.ics`) buttons.

### QR-code ticket and gate check-in
- Every paid registration has a secret 32-character code, shown as a QR code on the ticket.
- **Gate** screen (`/events/:id/check-in`): scan with the camera (when the browser supports `BarcodeDetector`) or type the code; shows the attendee list and marks attendance. A ticket used twice, or unpaid, is rejected.

### Favorites, reviews, coupons, recurring events and dashboard
- **Favorites:** ☆ on the event page and a list under *Favorites* (account menu).
- **Reviews:** after the event ends, people who checked in give 1 to 5 stars and a comment; the average shows on the event.
- **Coupons:** the organizer creates discount codes (%) per event, with usage limits and expiry; the participant applies them in *My tickets* before paying. A 100% coupon confirms without going through Mercado Pago.
- **Repeat event:** creates weekly, biweekly or monthly copies (up to 12) with the same tickets, respecting the plan limit.
- **Organizer dashboard:** registrations, attendance, queue and revenue per event, plus a chart of the last 14 days.
- **Payouts:** the organizer registers a Pix key and follows the balance per event; the admin sees what is due (net of refunds, with commission and deadline), pays by Pix and records the payout.
- **Installable app (PWA):** on mobile, "Add to home screen" opens the site full screen, with an icon and shortcuts (Pratique, My tickets). There is no offline mode.
- **End-to-end tests:** Playwright (`npm run e2e` in `web/`), also in CI.

### Group purchase, transfer and extra tickets
- **Group:** one person books a spot for each e-mail provided (each needs an account), respecting stock.
- **Transfer ticket:** the holder of a paid, unused ticket passes the spot to another account by e-mail.
- **Price tiers:** the same ticket has tiers in sequence; when one sells out, the next (at another price) takes over. The price paid is locked on the registration.
- **Clone event**, **export attendees to CSV** and **bulk actions** (admin) for people who manage a lot.

### Community
- **Follow organizer** (notifies about new events) and **saved search** (notifies when an event matching the filter appears).
- **Questions and answers** on the event page; the organizer's and asker's names link to the **public profile** (`/u/:id`).
- **Participation badges** (First race, Frequent athlete, Veteran, Legend) and **Refer a friend** (R$ 10 credit for the referrer and the new user, after the first paid ticket).
- **Tabbed profile** (My profile / Edit profile) with participation history and posted photos.
- Event **sponsors** and **results** (published by the organizer after the event ends).

### Photo gallery and moderation
Participants post photos on the event; the organizer approves them, anyone can report them, and a **moderator bot** blocks what looks inappropriate. Note: the bot is a **simple skin-tone heuristic (YCbCr), not artificial intelligence**; it is a first barrier and does not replace organizer/admin review.

### Waitlist
When a ticket sells out, people join the queue (`Join the waitlist`, on the event page) and see their position in *My tickets*. When a spot opens (cancellation, refund, an unpaid reservation that expired, a deleted account or an organizer who raised the quantity), the **first in line gets the spot automatically** and is notified on the site and by e-mail: free tickets are registered right away; paid ones get a 30-minute reservation to pay (if they don't, the spot goes to the next person). Once someone gets a spot, they leave the other queues for the same event.

### Organizer plans
Free (3 active events), Organizer R$ 19.90 (20) and Pro R$ 49.90 (unlimited), 30 days, one-off purchase through the same checkout. The limit is enforced when creating an event. Admins have no limit.

### Notifications
Bell in the header + `/notificacoes` page, and **e-mail** through a queue (outbox) sent in the background: registration confirmed, payment approved, plan activated, refund, time/place change, event canceled, **reminder 24 h before** the event.

### Reports and moderation
Any user can report an event; the admin sees the queue at `/admin/reports` and archives or removes the event (organizer and attendees are notified).

### Pratique (map)
Map built with Leaflet + OpenStreetMap showing courts, parks and tracks (places imported from OpenStreetMap, credited on the page), with a sport filter, "near me" (geolocation) and **place suggestion** by clicking on the map. Suggestions enter as pending and the admin approves them at `/admin/places`. Each place has community **reviews and photos**. Anyone who can't find their sport in the list can **suggest a new sport** ("Other"); the admin sees it at `/admin/sports`.

### Offline check-in and push notifications
- The Gate screen stores check-ins on the device when the internet drops and **syncs** when it returns.
- **Web push** (optional, the user grants permission in the browser) for the same notices that go to the bell and e-mail.

### Internationalization (PT / EN / ES)
The site detects the browser language (and there is a selector in the header). Screens, validations, server messages, page title and dates are translated. Technique: `tt('Portuguese text')` uses the text itself as the key, with EN/ES dictionaries and **pattern matching** for messages with variables; a test fails if any new phrase is left untranslated. **Not translated:** e-mails sent by the server (Portuguese only) and user-generated content (titles, comments, place names).

### Account and LGPD (Brazilian data protection law)
Sign-up with acceptance of the Terms, e-mail confirmation, password recovery, profile with photo, **export my data (JSON)** and **delete my account** (anonymization, asks for the password). `/termos` and `/privacidade` pages.

### Admin panel
Metrics, users (create, edit, deactivate, delete), events, sports and sport suggestions, reports, places, payouts, bulk actions and an **audit log** (who did what, and when).

### SEO and accessibility
Title and description, Open Graph and Twitter Card (with share image), JSON-LD structured data, `robots.txt`, dynamic `sitemap.xml` (one URL per event), canonical, static content with `h1`/`h2` for crawlers, 404 with a real status code, light/dark theme (in the account menu), keyboard navigation.

## Payments

The integration sits behind an interface (`services/payment_providers.py`):

- **`fake`** (default in development): a fake checkout page (`/pay/fake/:id`). It costs nothing and works in tests.
- **`mercadopago`**: Checkout Pro through the **Orders API** (`POST /v1/orders`; hosted page, the card never touches our server). Works with **free test credentials** (`TEST-...`) and test accounts from the developer dashboard, and with production ones (`APP_USR-...`) without code changes.

Important rules:
- **Confirmation always queries the provider** (the webhook body is not trusted); reference and amount are checked.
- A reservation is "held" for 30 min; once expired, it releases the stock. If the payment is approved after expiry, it is **refunded automatically**.
- **Refund**: the organizer/admin at any time; the participant up to 24 h before the event. The provider is called first: if it fails, nothing changes in the system.
- Out of scope (project decision): automatic split of the money to the organizer; payout is a manual Pix with tracking on the site.
- In production the provider is in **test mode**: nobody is actually charged.

Step-by-step setup (in Portuguese): [`docs/operacao.md`](docs/operacao.md).

## Security and privacy (LGPD)

- **Session in httpOnly cookies** (JavaScript never sees the token, nothing in `localStorage`): 15-min access token + 30-day **refresh token** with **rotation** and reuse detection (a token that was already used takes down the whole session), `SameSite=Lax`, `Secure` on https and **CSRF** protection through the `X-CSRF-Token` header. Changing the password logs out the other sessions. Endpoints: `POST /auth/token`, `/auth/refresh`, `/auth/logout`. API clients can still use `Authorization: Bearer`.
- Passwords hashed with argon2; rate limits on login and sign-up (in Postgres).
- Caddy with a **strict CSP**, HSTS, `X-Frame-Options: DENY`, `nosniff`, Referrer-Policy, Permissions-Policy.
- Image uploads validated (type, size, reprocessing).
- Minimal personal data; export and deletion by the data owner; Sentry (optional) does not send e-mail/IP.
- Webhook protected by a token; money actions only for authorized users.

## Tests and quality

```powershell
cd api;  ..\.venv\Scripts\python.exe -m pytest --cov=app --cov-fail-under=95   # ~640 tests, coverage above 95%
cd web;  npm run typecheck; npm test; npm run build                              # ~60 tests (including the one that ensures every phrase has a translation)
```
**CI** (`.github/workflows/ci.yml`) runs: ruff, pytest with 95% minimum coverage, frontend typecheck/tests/build and the Docker image builds.

## Deploy and operations

- AWS guide (EC2 + Caddy + backups, in Portuguese): [`docs/deploy-aws.md`](docs/deploy-aws.md).
- Operations (tested backups, monitoring, e-mail/domain, payments; in Portuguese): [`docs/operacao.md`](docs/operacao.md).
- `docker-compose.prod.yml` refuses to start without the required variables (including payment ones).
- Health checks: `/health` (alive) and `/health/ready` (checks the database; use it in the uptime monitor).
- Migrations run on their own when the API starts.
- To change the public address in SEO: `SITE_URL=https://yourdomain.com npm run build`, then adjust the API's `FRONTEND_URL` and the `Sitemap:` line in `web/public/robots.txt`.

## Folder structure

```
api/      FastAPI (app/api/routes, app/services, app/models, app/schemas, alembic, tests, scripts)
web/      Vue 3 (src/views, src/components, src/stores, src/api, public)
deploy/   Caddyfile, bootstrap, backup.sh, restore-test.sh, .env.example
docs/     deploy and operations guides
.github/  CI and deploy workflows
```

## What was verified and what was not

**Verified** with automated tests (API and frontend), build and local runs. **Not verified against real services**: Mercado Pago checkout/webhook/refund (tested only with a simulated transport and the fake provider), real e-mail delivery (tested with Mailpit), QR reading by camera on a phone and the full plans flow in production. Also **not tested against a real service**: an e-mail domain with SPF/DKIM on SES. The photo bot is heuristic (see above) and e-mails exist only in Portuguese. Test with the `TEST-...` credentials before using real values.

## Roadmap

Automatic plan renewal, translated e-mails (requires storing the user's language), image moderation with a real model and a custom domain with SPF/DKIM (pending DNS work, step by step in `docs/operacao.md` §6). Already delivered: waitlist, favorites, reviews, coupons, recurring events, organizer dashboard and payouts, group purchase, transfer, price tiers, community (follow, saved search, questions, badges, refer-a-friend), photo gallery, place reviews, offline check-in, web push, audit log, PT/EN/ES i18n, pre-rendered pages for crawlers and e2e tests in CI.

## License

[PolyForm Noncommercial 1.0.0](LICENSE): the code can be read, studied and used for **non-commercial** purposes. Commercial use needs the author's permission. OpenStreetMap data follows the ODbL license and demo photos have credits in `api/scripts/demo_photos/CREDITS.md`.
