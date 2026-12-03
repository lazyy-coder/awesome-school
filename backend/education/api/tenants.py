from rest_framework import generics

from education.models import Tenant

from .permissions import PublicAccessMixin
from .serializers.tenants import TenantDetailSerializer, TenantSerializer


class TenantList(PublicAccessMixin, generics.ListAPIView):
    serializer_class = TenantSerializer
    pagination_class = None

    def get_queryset(self):
        tenants = Tenant.objects.order_by("slug")
        if self.request.school_slug:
            return tenants.filter(slug=self.request.school_slug)
        return tenants


class TenantDetail(PublicAccessMixin, generics.RetrieveAPIView):
    serializer_class = TenantDetailSerializer
    queryset = Tenant.objects.all()
    lookup_field = "slug"
    lookup_url_kwarg = "tenant"
