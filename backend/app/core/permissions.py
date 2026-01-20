"""
Role-based access control (RBAC) for the Legal RAG system.
Defines user roles and their permissions.
"""

from enum import Enum
from functools import wraps
from typing import Callable

from fastapi import HTTPException, status


class UserRole(str, Enum):
    """User roles in the system."""
    ADMIN = "admin"
    LAWYER = "lawyer"
    PARALEGAL = "paralegal"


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
    
    # Case permissions
    CASE_READ = "case:read"
    CASE_CREATE = "case:create"
    CASE_UPDATE = "case:update"
    CASE_DELETE = "case:delete"
    
    # Admin permissions
    ADMIN_USER_MANAGE = "admin:user_manage"
    ADMIN_BACKUP = "admin:backup"
    ADMIN_RESTORE = "admin:restore"
    ADMIN_SETTINGS = "admin:settings"


# Role to permissions mapping
ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.ADMIN: set(Permission),  # Admin has all permissions
    
    UserRole.LAWYER: {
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
        # Full case access
        Permission.CASE_READ,
        Permission.CASE_CREATE,
        Permission.CASE_UPDATE,
        Permission.CASE_DELETE,
    },
    
    UserRole.PARALEGAL: {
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
        # Case read and create
        Permission.CASE_READ,
        Permission.CASE_CREATE,
    },
}


def has_permission(role: UserRole, permission: Permission) -> bool:
    """
    Check if a role has a specific permission.
    
    Args:
        role: User's role
        permission: Permission to check
        
    Returns:
        True if role has the permission, False otherwise
    """
    return permission in ROLE_PERMISSIONS.get(role, set())


def has_any_permission(role: UserRole, permissions: list[Permission]) -> bool:
    """
    Check if a role has any of the specified permissions.
    
    Args:
        role: User's role
        permissions: List of permissions to check
        
    Returns:
        True if role has any of the permissions, False otherwise
    """
    role_perms = ROLE_PERMISSIONS.get(role, set())
    return any(perm in role_perms for perm in permissions)


def has_all_permissions(role: UserRole, permissions: list[Permission]) -> bool:
    """
    Check if a role has all of the specified permissions.
    
    Args:
        role: User's role
        permissions: List of permissions to check
        
    Returns:
        True if role has all permissions, False otherwise
    """
    role_perms = ROLE_PERMISSIONS.get(role, set())
    return all(perm in role_perms for perm in permissions)


def require_permission(*required_permissions: Permission):
    """
    Decorator to require specific permissions for an endpoint.
    
    Args:
        *required_permissions: Permissions required to access the endpoint
        
    Returns:
        Decorated function that checks permissions before execution
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get current user from kwargs (injected by dependency)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            user_role = UserRole(current_user.role)
            
            # Check if user has required permissions
            if not has_all_permissions(user_role, list(required_permissions)):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_role(*allowed_roles: UserRole):
    """
    Decorator to require specific roles for an endpoint.
    
    Args:
        *allowed_roles: Roles allowed to access the endpoint
        
    Returns:
        Decorated function that checks role before execution
    """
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
