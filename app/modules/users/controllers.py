from typing import Annotated
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from app.modules.users.dependencies import UserServiceDep, CurrentUser
from app.modules.users.schemas import Register, UserRead, Token

router = APIRouter(prefix='/auth', tags=['Authentication'])


@router.post('/register', response_model=UserRead, status_code=201)
async def register(data: Register, service: UserServiceDep):
    return await service.register(data)


@router.post('/login', response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], service: UserServiceDep):
    return await service.login(form.username, form.password)


@router.get('/me', response_model=UserRead)
async def me(user: CurrentUser):
    return user
