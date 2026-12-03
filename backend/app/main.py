"""FinPilot AI FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import get_settings
from app.database.connection import SessionLocal, init_db
from app.routes import auth, budgets, chatbot, dashboard, documents, expenses, income, savings
from app.utils.exceptions import register_exception_handlers
from app.utils.seed import seed_default_categories


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and default categories on startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_default_categories(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description="Multi-Agent Intelligent Financial Management System",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(auth.router)
    app.include_router(income.router)
    app.include_router(expenses.router)
    app.include_router(budgets.router)
    app.include_router(savings.router)
    app.include_router(dashboard.router)
    app.include_router(chatbot.router)
    app.include_router(documents.router)

    @app.get("/api/health", tags=["Health"])
    def health_check():
        return {"status": "ok", "app": settings.APP_NAME}

    return app


app = create_app()
