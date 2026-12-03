from .models import Tenant


def staff_tenants(user):
    if user.is_authenticated and user.is_active and user.is_staff:
        return Tenant.objects.filter(staffprofile__user=user)
    return Tenant.objects.none()
