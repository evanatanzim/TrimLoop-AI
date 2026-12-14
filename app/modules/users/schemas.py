from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Register(BaseModel):
    model_config = ConfigDict(extra='forbid')
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    full_name: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'
