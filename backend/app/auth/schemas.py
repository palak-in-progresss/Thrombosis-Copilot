"""Pydantic v2 contracts for session authentication endpoints."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, StrictStr

from app.schemas.evaluation import NonEmptyStr


class LoginRequest(BaseModel):
    """Credential payload submitted to POST /api/v1/auth/login."""

    model_config = ConfigDict(extra="forbid")

    username: StrictStr = Field(min_length=1, max_length=64)
    password: StrictStr = Field(min_length=1, max_length=128)


class AuthenticatedUserInfo(BaseModel):
    """Non-sensitive authenticated demo operator summary."""

    model_config = ConfigDict(extra="forbid")

    user_id: uuid.UUID
    username: NonEmptyStr
    role: Literal["research_reviewer", "admin"]


class AuthSessionResponse(BaseModel):
    """Returned on successful login."""

    model_config = ConfigDict(extra="forbid")

    authenticated: Literal[True] = True
    user: AuthenticatedUserInfo
    csrf_token: NonEmptyStr
    expires_at: datetime
    research_notice: NonEmptyStr


class AuthSessionStatusResponse(BaseModel):
    """Returned by GET /api/v1/auth/session without emitting secrets."""

    model_config = ConfigDict(extra="forbid")

    authenticated: bool
    user: AuthenticatedUserInfo | None = None
    csrf_token: NonEmptyStr | None = None
    expires_at: datetime | None = None
    research_notice: NonEmptyStr


class LogoutResponse(BaseModel):
    """Returned on POST /api/v1/auth/logout."""

    model_config = ConfigDict(extra="forbid")

    authenticated: Literal[False] = False
    detail: NonEmptyStr
