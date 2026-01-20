"""
Unit tests for role-based permissions.
"""

import pytest
from app.core.permissions import (
    UserRole,
    Permission,
    has_permission,
    has_any_permission,
    has_all_permissions,
    ROLE_PERMISSIONS
)


class TestPermissions:
    """Tests for permission checking functions."""
    
    def test_admin_has_all_permissions(self):
        """Test that admin has all permissions."""
        for perm in Permission:
            assert has_permission(UserRole.ADMIN, perm) is True
    
    def test_lawyer_permissions(self):
        """Test lawyer role permissions."""
        # Lawyers should have document permissions
        assert has_permission(UserRole.LAWYER, Permission.DOCUMENT_READ) is True
        assert has_permission(UserRole.LAWYER, Permission.DOCUMENT_CREATE) is True
        assert has_permission(UserRole.LAWYER, Permission.DOCUMENT_DELETE) is True
        
        # Lawyers should NOT have admin permissions
        assert has_permission(UserRole.LAWYER, Permission.ADMIN_USER_MANAGE) is False
        assert has_permission(UserRole.LAWYER, Permission.ADMIN_BACKUP) is False
    
    def test_paralegal_permissions(self):
        """Test paralegal role permissions."""
        # Paralegals can read and create documents
        assert has_permission(UserRole.PARALEGAL, Permission.DOCUMENT_READ) is True
        assert has_permission(UserRole.PARALEGAL, Permission.DOCUMENT_CREATE) is True
        
        # Paralegals cannot delete documents
        assert has_permission(UserRole.PARALEGAL, Permission.DOCUMENT_DELETE) is False
        
        # Paralegals cannot manage routines
        assert has_permission(UserRole.PARALEGAL, Permission.ROUTINE_DELETE) is False
    
    def test_has_any_permission(self):
        """Test has_any_permission function."""
        perms = [Permission.DOCUMENT_READ, Permission.ADMIN_BACKUP]
        
        # Paralegal has DOCUMENT_READ but not ADMIN_BACKUP
        assert has_any_permission(UserRole.PARALEGAL, perms) is True
        
        # Admin has both
        assert has_any_permission(UserRole.ADMIN, perms) is True
    
    def test_has_all_permissions(self):
        """Test has_all_permissions function."""
        perms = [Permission.DOCUMENT_READ, Permission.DOCUMENT_CREATE]
        
        # Both lawyer and paralegal have these
        assert has_all_permissions(UserRole.LAWYER, perms) is True
        assert has_all_permissions(UserRole.PARALEGAL, perms) is True
        
        # Paralegal doesn't have delete
        perms_with_delete = perms + [Permission.DOCUMENT_DELETE]
        assert has_all_permissions(UserRole.PARALEGAL, perms_with_delete) is False
        assert has_all_permissions(UserRole.LAWYER, perms_with_delete) is True
