from rest_framework.permissions import BasePermission


class IsStaff(BasePermission):
    """Allow access only to back-office (admin dashboard) users."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
