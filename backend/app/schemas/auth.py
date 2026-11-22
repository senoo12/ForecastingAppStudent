import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.school import SchoolOut


class RegisterSchool(BaseModel):
    role: Literal["sekolah"]
    name: str = Field(min_length=3)
    npsn: str
    email: EmailStr
    password: str = Field(min_length=8)
    password_confirmation: str

    @field_validator("npsn")
    @classmethod
    def _npsn_format(cls, v: str) -> str:
        if not (len(v) == 8 and v.isdigit()):
            raise ValueError("npsn harus 8 digit angka")
        return v

    @model_validator(mode="after")
    def _passwords_match(self) -> "RegisterSchool":
        if self.password != self.password_confirmation:
            raise ValueError("password_confirmation tidak sama dengan password")
        return self


class RegisterKemen(BaseModel):
    role: Literal["kemendikbud"]
    name: str = Field(min_length=3)
    unit: str
    email: EmailStr
    password: str = Field(min_length=8)
    password_confirmation: str

    @model_validator(mode="after")
    def _passwords_match(self) -> "RegisterKemen":
        if self.password != self.password_confirmation:
            raise ValueError("password_confirmation tidak sama dengan password")
        return self


class LoginRequest(BaseModel):
    role: Literal["sekolah", "kemendikbud"]
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    role: Literal["sekolah", "kemendikbud"]
    name: str
    unit: str | None = None
    school: SchoolOut | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    user: UserOut
