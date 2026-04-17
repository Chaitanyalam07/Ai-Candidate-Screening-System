from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.token import Token
from app.schemas.user import UserRead

AllowedSignupRole = Literal["candidate", "recruiter"]


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field("", alias="name")
    role: AllowedSignupRole = "candidate"

    model_config = {
        "populate_by_name": True,
    }


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class AuthResponse(Token):
    user: UserRead
