# ReflexStock — B2B Wholesale Inventory, Purchase Orders & Real-Time Analytics Platform

A production-ready full-stack **Python Reflex (`rx`)** inventory and B2B wholesale order system styled in **Dribbble UI**, backed by persistent **SQLite (`reflex.db`)** with real-time WebSocket cross-tab synchronization, reactive **`rx.recharts`** analytics, non-blocking background telemetry streaming, state optimization, and **Docker Compose + Reflex Cloud** deployment configurations.

---

## Project Evaluation Rubric & Finals Requirements Coverage (135 / 135)

| Area | Implementation in ReflexStock |
| :--- | :--- |
| **Authentication & Role Control** | Salted PBKDF2-HMAC-SHA256 hashing (`security.py`), session tokens, strict `/admin` & `/shop` route guards (`guards.py`), and PIN-protected `/admin-signup`. |
| **Admin Inventory (CRUD & Stock)** | Full CRUD, Archive, Trash/Restore, Warehouse Bin & Supplier tracking, dynamic stock health tags (`Optimal`, `Low Stock`, `Over-Stock`, `Out of Stock`), and immutable SQLite `stock_movements` audit log. |
| **User Cart & Checkout** | Dribbble 4-column frameless Shot Cards + 1-click Quick-Order Table (`+1`/`+5`), persistent slide-over `PO Draft` drawer, live totals, and multi-term (`Net-30 Invoice`, `Bank Transfer`, `COD`) atomic `PO-` checkout. |
| **Real-Time Sync & Stock Update** | Direct WebSocket delta broadcast bus (`sync_bus.py`) updating stock quantities, orders, draft POs, ledger entries, and live charts across tabs without manual refresh. |
| **Data Visualization & Streaming** | Dedicated `Analytics` tab (`analytics_charts.py`) with 5 reactive `rx.recharts` charts (Live Telemetry `LineChart`, Stock vs. Reorder `BarChart`, Category Valuation `PieChart`, PO Revenue `AreaChart`, Movement Flow `BarChart`) plus non-blocking `@rx.event(background=True)` telemetry streaming and `httpx.AsyncClient` FX sync with `async with self:` locking and loading/error guards. |
| **Performance & State Optimization** | Modular `AnalyticsState(InventoryState)` substate, backend-only `_` vars excluded from WebSocket payloads, `@rx.var(cache=True)` cached computed vars across all states, and 250ms `rx.debounce_input` on all search inputs. |
| **Cross-Device Responsiveness** | Adaptive breakpoints (`initial`, `sm`, `md`, `lg`, `xl`), mobile top bar + slide-out drawer, horizontally scrollable tables, responsive Recharts containers, and `overflow-x: hidden` root protection. |
| **Deployment & Observability** | Multi-stage `Dockerfile`, 3-service `docker-compose.yml` (`frontend` Nginx + `backend` Reflex prod + `redis`), `deploy/nginx.conf` & `deploy/Caddyfile` (HTTPS/TLS), Reflex Cloud workflow, `/api/health` + `/healthz` JSON DB probes, and structured HTTP/WebSocket logging. |

---

## Quick Start (Local Development)

```powershell
.\venv\Scripts\python.exe -m reflex run
```

Open `http://localhost:3000` in your browser.

### Demo Accounts
| Role | Username | Email | Password | Route |
| :--- | :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin@reflexstock.io` | `admin123` | `/admin` |
| **Buyer** | `user` | `user@reflexstock.io` | `user123` | `/shop` |
| **Buyer** | `student` | `student@reflexstock.io` | `user123` | `/shop` |
| **Buyer** | `jane` | `jane@reflexstock.io` | `jane123` | `/shop` |

Admin Sign-Up (`/admin-signup`) default PIN: `12345` (configurable via `ADMIN_SIGNUP_PIN` or Admin settings modal).

---

## Production Deployment

### Option A: Render (Free Docker Web Service — Automatic HTTPS/TLS)

ReflexStock includes a self-contained single-container Render target (`Dockerfile` final stage `render`) and a Render Blueprint ([render.yaml](render.yaml)) running **Nginx + Reflex Production Backend (`GRANIAN_WORKERS=1`)** on Render's injected `$PORT`.

1. Commit and push this repository to GitHub (`origin`: `https://github.com/Jcateo187/inventory_system.git`).
2. In your **Render Dashboard** (`https://dashboard.render.com`):
   - Click **New +** → **Blueprint** → select your GitHub repository → Render automatically reads `render.yaml` (`runtime: docker`, `plan: free`, `region: singapore`, `healthCheckPath: /api/health`) and deploys!
   - *(Or click **New +** → **Web Service** → select your GitHub repo → set **Language / Runtime** to **Docker**, **Instance Type** to **Free**, **Health Check Path** to `/api/health`, and click **Deploy Web Service**.)*
3. *(Recommended for permanent cloud persistence & visual Table Editor)*: In your Render Web Service → **Environment**, add a secret `DATABASE_URL` pointing to your **Supabase IPv4 Session Pooler** (`postgresql://postgres.<ref>:<password>@aws-1-<region>.pooler.supabase.com:5432/postgres?sslmode=require`). ReflexStock automatically detects `DATABASE_URL`, switches from SQLite to pooled Supabase PostgreSQL, creates all 8 tables, and reports `"engine": "supabase_postgresql"` on `/api/health`.
4. Once live, open `https://<your-service>.onrender.com` and verify `https://<your-service>.onrender.com/api/health` returns `{"status": "ok", ...}`.

### Option B: Docker Compose (Frontend Nginx + Reflex Prod Backend + Redis)

1. Copy the environment template and adjust your public domain/origin values:
   ```bash
   cp .env.example .env
   ```
2. Build and launch the full production stack:
   ```bash
   docker compose up --build -d
   ```
3. Verify container health and JSON observability probe:
   ```bash
   docker compose ps
   curl -s http://localhost/api/health
   ```
4. **Reverse Proxy & TLS (HTTPS)**:
   - `deploy/nginx.conf` serves the compiled SPA (`reflex export --frontend-only`) and proxies WebSocket `/_event` (with `Upgrade` / `Connection: upgrade` and 24h read timeout), `/_upload`, `/ping`, and `/api/health` to `backend:8000`.
   - For automatic Let's Encrypt HTTPS certificates on a custom domain, place Caddy in front of `frontend:80` using `deploy/Caddyfile` (`APP_DOMAIN=stock.yourdomain.com`).
   - Always set `API_URL=https://stock.yourdomain.com`, `DEPLOY_URL=https://stock.yourdomain.com`, and `CORS_ALLOWED_ORIGINS=https://stock.yourdomain.com` in `.env` so WebSockets and HSTS work seamlessly behind TLS.

### Option B: Reflex Cloud Deployment

1. Authenticate with Reflex Cloud from your virtual environment:
   ```powershell
   .\venv\Scripts\python.exe -m reflex login
   ```
2. Deploy directly from the project root (with production secrets/env vars):
   ```powershell
   .\venv\Scripts\python.exe -m reflex deploy --env ADMIN_SIGNUP_PIN=12345 --env LOG_LEVEL=INFO
   ```
3. Reflex Cloud automatically manages TLS/HTTPS termination, WebSocket routing, and horizontal scaling while `rxconfig.py` reads `API_URL`, `DEPLOY_URL`, and `REDIS_URL` from the cloud runtime environment.

---

## Health Checks & Observability Logging

- **JSON Health Endpoint**: `GET /api/health` (alias `GET /healthz`)
  - Unthrottled by rate limiters for Docker `HEALTHCHECK`, Nginx/Caddy, and uptime monitors.
  - Executes a live SQLite probe (`SELECT 1`, row counts, query latency in ms) off the main event loop and reports service uptime, active WebSocket connections, and Redis status (`200 OK` or `503 Service Unavailable`).
- **Reflex Native Ping**: `GET /ping`
- **Structured Logging (`reflexstock.observability`)**:
  - Logs dynamic HTTP request method, path, status, latency (`duration_ms`), client IP, rate-limit events, and WebSocket connect/disconnect counts.
  - Controlled via the `LOG_LEVEL` environment variable (`DEBUG`, `INFO`, `WARNING`, `ERROR`).
