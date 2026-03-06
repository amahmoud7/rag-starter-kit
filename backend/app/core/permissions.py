"""
Role-based access control (RBAC) for the RAG system.
Defines user roles and their permissions.

CUSTOMIZATION: Modify UserRole enum and ROLE_PERMISSIONS mapping
to match your domain's organizational roles.
"""

from enum import Enum
from functools import wraps
from typing import Callable

from fastapi import HTTPException, status


class UserRole(str, Enum):
    """
    User roles in the system.
    CUSTOMIZATION: Change these to match your organization's roles.
    Examples: FSE, ANALYST, DIRECTOR, etc.
    """
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"


class Permission(str, Enum):
    """Available permissions in the system."""
    # Document permissions
    DOCUMENT_READ = "document:read"
    DOCUMENT_CREATE = "document:create"
    DOCUMENT_UPDATE = "document:update"
    DOCUMENT_DELETE = "document:delete"

    # Chat permissions
    CHAT_READ = "chat:read"
    CHAT_CREATE = "chat:create"
    CHAT_DELETE = "chat:delete"

    # Routine permissions
    ROUTINE_READ = "routine:read"
    ROUTINE_CREATE = "routine:create"
    ROUTINE_UPDATE = "routine:update"
    ROUTINE_DELETE = "routine:delete"

    # Prompt permissions
    PROMPT_READ = "prompt:read"
    PROMPT_CREATE = "prompt:create"
    PROMPT_UPDATE = "prompt:update"
    PROMPT_DELETE = "prompt:delete"

    # Entity permissions (domain objects — cases, reports, etc.)
    ENTITY_READ = "entity:read"
    ENTITY_CREATE = "entity:create"
    ENTITY_UPDATE = "entity:update"
    ENTITY_DELETE = "entity:delete"

    # Admin permissions
    ADMIN_USER_MANAGE = "admin:user_manage"
    ADMIN_BACKUP = "admin:backup"
    ADMIN_RESTORE = "admin:restore"
    ADMIN_SETTINGS = "admin:settings"


# Role to permissions mapping
# CUSTOMIZATION: Adjust which permissions each role gets
ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.ADMIN: set(Permission),  # Admin has all permissions

    UserRole.MANAGER: {
        # Full document access
        Permission.DOCUMENT_READ,
        Permission.DOCUMENT_CREATE,
        Permission.DOCUMENT_UPDATE,
        Permission.DOCUMENT_DELETE,
        # Full chat access
        Permission.CHAT_READ,
        Permission.CHAT_CREATE,
        Permission.CHAT_DELETE,
        # Full routine access
        Permission.ROUTINE_READ,
        Permission.ROUTINE_CREATE,
        Permission.ROUTINE_UPDATE,
        Permission.ROUTINE_DELETE,
        # Full prompt access
        Permission.PROMPT_READ,
        Permission.PROMPT_CREATE,
        Permission.PROMPT_UPDATE,
        Permission.PROMPT_DELETE,
        # Full entity access
        Permission.ENTITY_READ,
        Permission.ENTITY_CREATE,
        Permission.ENTITY_UPDATE,
        Permission.ENTITY_DELETE,
    },

    UserRole.USER: {
        # Read-only document access, can create but not delete
        Permission.DOCUMENT_READ,
        Permission.DOCUMENT_CREATE,
        # Chat access
        Permission.CHAT_READ,
        Permission.CHAT_CREATE,
        # Read-only routine access
        Permission.ROUTINE_READ,
        # Prompt access
        Permission.PROMPT_READ,
        Permission.PROMPT_CREATE,
        # Entity read and create
        Permission.ENTITY_READ,
        Permission.ENTITY_CREATE,
    },
}


def has_permission(role: UserRole, permission: Permission) -> bool:
    """Check if a role has a specific permission."""
    return permission in ROLE_PERMISSIONS.get(role, set())


def has_any_permission(role: UserRole, permissions: list[Permission]) -> bool:
    """Check if a role has any of the specified permissions."""
    role_perms = ROLE_PERMISSIONS.get(role, set())
    return any(perm in role_perms for perm in permissions)


def has_all_permissions(role: UserRole, permissions: list[Permission]) -> bool:
    """Check if a role has all of the specified permissions."""
    role_perms = ROLE_PERMISSIONS.get(role, set())
    return all(perm in role_perms for perm in permissions)


def require_permission(*required_permissions: Permission):
    """Decorator to require specific permissions for an endpoint."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )

            user_role = UserRole(current_user.role)

            if not has_all_permissions(user_role, list(required_permissions)):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )

            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_role(*allowed_roles: UserRole):
    """Decorator to require specific roles for an endpoint."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )

            user_role = UserRole(current_user.role)

            if user_role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role {user_role.value} not authorized"
                )

            return await func(*args, **kwargs)
        return wrapper
    return decorator
