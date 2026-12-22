import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app.api.health import router
from app.api.auth import router as auth_router
from app.api.evaluation import router as evaluation_router
from app.services.auth import current_user
from app.api.upload import router as upload_router
from app.api.knowledge import router as knowledge_router
from app.api.research import router as research_router
from app.api.threads import router as threads_router
from app.core.config import PROJECT_ROOT, Settings
from app.core.database import Database
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.services.llm import TextModel

logger = logging.getLogger("lexai")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.log_level)
        database_path = PROJECT_ROOT / settings.database_path
        database_path.parent.mkdir(parents=True, exist_ok=True)
        database = Database(database_path)
        application.state.database = database
        application.state.settings = settings
        model = TextModel(settings)
        application.state.text_model = model
        try:
            await run_in_threadpool(database.initialize_schema)
            await run_in_threadpool(database.check_connection)
            logger.info("LexAI started and SQLite connection verified")
            yield
        finally:
            await run_in_threadpool(model.close)
            await run_in_threadpool(database.engine.dispose)
            logger.info("SQLite engine disposed")

    application = FastAPI(title="LexAI", version="0.1.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )
    register_error_handlers(application)
    application.include_router(router)
    application.include_router(auth_router)
    application.include_router(evaluation_router)
    application.include_router(upload_router)
    application.include_router(knowledge_router, dependencies=[Depends(current_user)])
    application.include_router(research_router)
    application.include_router(threads_router)
    return application


app = create_app()
