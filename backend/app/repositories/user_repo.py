import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_google_sub(self, google_sub: str) -> User | None:
        stmt = select(User).where(User.google_sub == google_sub)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(
        self,
        name: str,
        email: str,
        hashed_password: str | None = None,
        auth_provider: str = "local",
        google_sub: str | None = None,
    ) -> User:
        user = User(
            name=name,
            email=email.lower(),
            hashed_password=hashed_password,
            auth_provider=auth_provider,
            google_sub=google_sub,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user
