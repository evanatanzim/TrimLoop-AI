from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.errors import Conflict
from app.modules.users.models import User


class UserRepository:
    def __init__(self, session):
        self.session = session

    async def by_email(self, email):
        return await self.session.scalar(select(User).where(User.email == email.lower()))

    async def by_id(self, user_id):
        return await self.session.get(User, user_id)

    async def save(self, user):
        self.session.add(user)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise Conflict('Email already registered') from None
        await self.session.refresh(user)
        return user
