from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models
from app.auth.router import router as auth_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import async_engine
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description=settings.PROJECT_DESCRIPTION,
)

app.include_router(auth_router)
app.include_router(users_router)


@app.get("/")
async def root():
    return {"message": "Core Auth API is running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
