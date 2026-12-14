import asyncio
from app.core.config import get_settings
from app.db.session import session_factory, get_engine
from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import Register


async def create_admin():
    settings = get_settings()
    if not settings.admin_email and not settings.admin_password.get_secret_value():
        print('Admin not configured; set ADMIN_EMAIL and ADMIN_PASSWORD to create an admin.')
        return
    data = Register(email=settings.admin_email, full_name='Factory Administrator', password=settings.admin_password.get_secret_value())
    async with session_factory()() as session:
        repo = UserRepository(session)
        existing = await repo.by_email(data.email.lower())
        if existing:
            if existing.role != 'admin':
                raise RuntimeError('Admin email belongs to an officer. Choose a separate admin email.')
            print('Admin already exists; password unchanged.')
            return
        await repo.save(User(email=data.email.lower(), full_name=data.full_name, hashed_password=hash_password(data.password), role='admin'))
    print('Admin created.')


async def main():
    try:
        await create_admin()
    finally:
        await get_engine().dispose()


if __name__ == '__main__':
    asyncio.run(main())
