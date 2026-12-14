from starlette.concurrency import run_in_threadpool
from app.core.errors import Conflict, Unauthorized
from app.core.security import hash_password, verify_password, create_token, token_user_id
from app.modules.users.models import User

# A dummy hash makes a nonexistent account go through password verification too.
DUMMY_HASH = hash_password('not-an-account-password')


class UserService:
    def __init__(self, repo):
        self.repo = repo

    async def register(self, data):
        email = data.email.lower()
        if await self.repo.by_email(email):
            raise Conflict('Email already registered')
        hashed = await run_in_threadpool(hash_password, data.password)
        return await self.repo.save(User(email=email, full_name=data.full_name, hashed_password=hashed, role='officer'))

    async def login(self, email, password):
        user = await self.repo.by_email(email)
        valid = await run_in_threadpool(verify_password, password, user.hashed_password if user else DUMMY_HASH)
        if not user or not user.is_active or not valid:
            raise Unauthorized('Invalid email or password')
        return {'access_token': create_token(user.id), 'token_type': 'bearer'}

    async def current_user(self, token):
        user = await self.repo.by_id(token_user_id(token))
        if not user or not user.is_active:
            raise Unauthorized('Invalid or expired token')
        return user
