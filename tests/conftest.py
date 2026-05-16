import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from app.core.redis import close_redis_client, get_redis_client
from app.db.base import Base
from app.db.session import async_engine
from app.main import app


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def prepare_test_environment():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    redis_client = await get_redis_client()
    await redis_client.flushdb()

    yield

    redis_client = await get_redis_client()
    await redis_client.flushdb()
    await close_redis_client()


@pytest_asyncio.fixture(loop_scope="session")
async def client(prepare_test_environment):
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as async_client:
            yield async_client
