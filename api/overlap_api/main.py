"""FastAPI application factory."""

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker
from starlette.middleware.base import RequestResponseEndpoint

from overlap_api import __version__
from overlap_api.analysis.holdings import PortfolioCache
from overlap_api.config import Settings, get_settings
from overlap_api.db.session import make_engine
from overlap_api.funds.nav import Fetcher, mfapi_fetcher
from overlap_api.funds.service import IndexCache
from overlap_api.ratelimit import FixedWindowLimiter, RateLimitMiddleware, parse_limit
from overlap_api.routers import analysis, funds, health


def create_app(settings: Settings | None = None, nav_fetcher: Fetcher | None = None) -> FastAPI:
    settings = settings or get_settings()
    is_prod = settings.app_env == "production"

    app = FastAPI(
        title="Overlap API",
        version=__version__,
        # No public schema browser in production.
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/openapi.json",
    )

    # Rate limit every route by client address (in-memory; see app/ratelimit.py).
    limit, window = parse_limit(settings.rate_limit_default)
    app.add_middleware(
        RateLimitMiddleware,
        limiter=FixedWindowLimiter(limit, window),
        exempt=(frozenset({"/health"}) if settings.app_env == "production" else frozenset()),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        max_age=600,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    engine = make_engine(settings.database_url)
    app.state.sessionmaker = sessionmaker(bind=engine, expire_on_commit=False)
    app.state.index_cache = IndexCache()
    app.state.portfolio_cache = PortfolioCache()
    app.state.nav_fetcher = nav_fetcher or mfapi_fetcher(
        settings.mfapi_base_url, settings.source_user_agent
    )

    app.include_router(health.router)
    app.include_router(funds.router)
    app.include_router(analysis.router)
    return app


app = create_app()
