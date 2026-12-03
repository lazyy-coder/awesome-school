from rest_framework.permissions import AllowAny, BasePermission

from education.staff_access import staff_tenants


class PublicAccessMixin:
    permission_classes = [AllowAny]
    authentication_classes = []


class CanViewApplications(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("education.view_application") and staff_tenants(request.user).exists()
