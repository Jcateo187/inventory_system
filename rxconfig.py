"""ReflexStock Configuration — supports local dev, Render Docker, Docker Compose (Redis + Nginx/Caddy), and Reflex Cloud."""

import os
import reflex as rx

api_url = os.getenv("API_URL", "").strip()
deploy_url = (os.getenv("DEPLOY_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip()
redis_url = os.getenv("REDIS_URL", "").strip()
db_url = os.getenv("DB_URL", "").strip()
cors_env = os.getenv("CORS_ALLOWED_ORIGINS", "").strip()
render_external_url = os.getenv("RENDER_EXTERNAL_URL", "").strip()

config_kwargs: dict = {
    "app_name": "inventory_system",
    "show_built_with_reflex": False,
    "plugins": [
        rx.plugins.SitemapPlugin(),
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(
                appearance="light",
                has_background=True,
                radius="large",
                accent_color="crimson",
                gray_color="mauve",
            )
        ),
    ],
}

if cors_env:
    config_kwargs["cors_allowed_origins"] = [o.strip() for o in cors_env.split(",") if o.strip()]
elif render_external_url:
    config_kwargs["cors_allowed_origins"] = [
        render_external_url.rstrip("/"),
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]

if api_url:
    config_kwargs["api_url"] = api_url
if deploy_url:
    config_kwargs["deploy_url"] = deploy_url
if redis_url:
    config_kwargs["redis_url"] = redis_url
if db_url:
    config_kwargs["db_url"] = db_url

config = rx.Config(**config_kwargs)
