import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from database import AsyncSessionLocal, engine, Base
from models import User
from auth import get_password_hash

async def create_superuser():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        username = input("Enter superuser username: ")
        password = input("Enter superuser password: ")
        first_name = input("Enter superuser first name: ")
        last_name = input("Enter superuser last name: ")
        phone_number = input("Enter superuser phone number: ")

        hashed_password = get_password_hash(password)

        superuser = User(
            username=username,
            hashed_password=hashed_password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            is_superuser=True,
            is_active=True
        )
        session.add(superuser)
        await session.commit()
        await session.refresh(superuser)
        print(f"Superuser '{username}' created successfully!")

if __name__ == "__main__":
    asyncio.run(create_superuser())