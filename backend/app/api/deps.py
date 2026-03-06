"""
API Dependencies - Authentication, authorization, and service injection.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import verify_access_token, TokenExpiredError, InvalidTokenError
from app.core.permissions import UserRole, Permission, has_permission
from app.db.supabase import UserRepository
from app.models.user import User


security = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]
) -> User:
    """Get the current authenticated user from JWT token."""
    try:
        payload = verify_access_token(credentials.credentials)
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )

        user_repo = UserRepository()
        user_data = await user_repo.get_by_id(user_id)

        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user_data.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled"
            )

        return User(**user_data)

    except TokenExpiredError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """Get current user and verify they are active."""
    return current_user


def require_role(*roles: UserRole):
    """Dependency that requires specific roles."""
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        if UserRole(current_user.role) not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {current_user.role} not authorized"
            )
        return current_user
    return role_checker


def require_permissions(*permissions: Permission):
    """Dependency that requires specific permissions."""
    async def permission_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        user_role = UserRole(current_user.role)
        for perm in permissions:
            if not has_permission(user_role, perm):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing permission: {perm.value}"
                )
        return current_user
    return permission_checker


# --- Service dependency providers ---

def get_rag_pipeline():
    """Provide the RAG pipeline instance."""
    from app.services.rag.pipeline import rag_pipeline
    return rag_pipeline


def get_claude_service():
    """Provide the Claude LLM service instance."""
    from app.services.llm.claude import claude_service
    return claude_service


def get_query_router():
    """Provide the query router instance."""
    from app.services.query.text_to_sql import query_router
    return query_router


def get_storage_service():
    """Provide the configured storage backend."""
    from app.config import settings
    if settings.aws_s3_bucket and settings.aws_access_key_id:
        from app.services.storage.s3 import S3StorageService
        return S3StorageService()
    from app.services.storage.local import LocalStorageService
    return LocalStorageService()


# Common type aliases for dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
ActiveUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
ManagerOrAdmin = Annotated[User, Depends(require_role(UserRole.ADMIN, UserRole.MANAGER))]
