from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import ForbiddenError
from app.dependencies.db import DbSession
from app.models.user import User, UserRole
from app.repositories.user import UserRepository
from app.services.audit import set_audit_actor
from app.services.auth import AuthService

_bearer = HTTPBearer()


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:45]
    return request.client.host if request.client else None


def get_current_user(
    request: Request,
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
) -> User:
    user_repo = UserRepository(db)
    auth_service = AuthService(user_repo)
    user = auth_service.get_current_user_from_token(credentials.credentials)
    # Identify the actor for the audit log written on flush
    set_audit_actor(db, user, client_ip(request))
    return user


def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.admin:
        raise ForbiddenError("Admin access required")
    return current_user


def require_billing_access(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.admin:
        raise ForbiddenError("Acesso restrito a administradores")
    return current_user


def require_port_management(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role not in (UserRole.admin, UserRole.manager):
        raise ForbiddenError("Acesso restrito a administradores e gerentes")
    return current_user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
BillingUser = Annotated[User, Depends(require_billing_access)]
PortManagerUser = Annotated[User, Depends(require_port_management)]
