from typing import Annotated
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from app.core.errors import Unauthorized, Forbidden
from app.db.session import SessionDep
from app.modules.users.repositories import UserRepository
from app.modules.users.services import UserService
from app.modules.users.models import User


def get_user_service(session: SessionDep):
    return UserService(UserRepository(session))


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
oauth = OAuth2PasswordBearer(tokenUrl='/api/v1/auth/login', auto_error=False)


async def get_current_user(service: UserServiceDep, token: Annotated[str | None, Depends(oauth)]):
    if not token:
        raise Unauthorized('Authentication required')
    return await service.current_user(token)


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUser):
    if user.role != 'admin':
        raise Forbidden('Admin access required')
    return user


AdminUser = Annotated[User, Depends(require_admin)]
