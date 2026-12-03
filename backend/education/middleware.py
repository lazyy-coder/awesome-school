from django.conf import settings
from django.http import Http404, HttpResponseForbidden
from django.utils.deprecation import MiddlewareMixin

from .models import Tenant
from .staff_access import staff_tenants


class SchoolDomainMiddleware(MiddlewareMixin):
    def process_view(self, request, view, args, kwargs):
        hostname = request.get_host().split(":")[0].lower().rstrip(".")
        request.school_slug = settings.SCHOOL_DOMAINS.get(hostname)
        # The unexposed backend service also accepts tenant-scoped calls from Next.js.
        if request.school_slug and "tenant" in kwargs and kwargs["tenant"] != request.school_slug:
            raise Http404
        match = request.resolver_match
        request.staff_tenant = None
        if match.app_name == "admin" and match.url_name not in ("login", "logout") and request.user.is_authenticated:
            tenants = staff_tenants(request.user)
            if request.school_slug:
                request.staff_tenant = tenants.filter(slug=request.school_slug).first()
                if request.staff_tenant is None:
                    return HttpResponseForbidden("이 서비스의 운영자 계정으로 로그인해 주세요.")
            else:
                # On an internal host only a single assignment identifies the intended service.
                try:
                    request.staff_tenant = tenants.get()
                except Tenant.DoesNotExist:
                    pass
                except Tenant.MultipleObjectsReturned:
                    return HttpResponseForbidden("담당 서비스의 도메인에서 관리자 화면을 열어 주세요.")
        return None
