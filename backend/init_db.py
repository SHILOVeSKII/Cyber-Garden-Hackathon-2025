import asyncio
from backend.database import Base, engine
from backend.models.user import User  # noqa: F401
from backend.models.refresh_token import RefreshToken  # noqa: F401
from backend.models.history import History  # noqa: F401


async def init_db(max_retries: int = 5, retry_delay: int = 2):
    for attempt in range(max_retries):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            print("Database tables created successfully")
            return
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Database connection attempt {attempt + 1} failed: {e}")
                print(f"Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
            else:
                print(f"Failed to connect to database after {max_retries} attempts")
                raise
