from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

# DATABASE_URL = "mysql+asyncmy://root:root@127.0.0.1:3306/fire_db"
DATABASE_URL = "sqlite+aiosqlite:///./fire_cases.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session