import asyncio
from app.core.db import engine, Base
# Import all models to ensure they are registered with Base.metadata
from app.models import user, mess, shop, review

async def init_db():
    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully.")
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(init_db())
