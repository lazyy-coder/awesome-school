from django.shortcuts import get_object_or_404
from rest_framework import generics

from education.models import Course, Tenant

from .permissions import PublicAccessMixin
from .serializers.courses import CourseSerializer


class CourseList(PublicAccessMixin, generics.ListAPIView):
    serializer_class = CourseSerializer
    pagination_class = None

    def get_queryset(self):
        tenant = get_object_or_404(Tenant, slug=self.kwargs["tenant"])
        return tenant.courses.all()


class CourseDetail(PublicAccessMixin, generics.RetrieveAPIView):
    serializer_class = CourseSerializer
    lookup_field = "slug"
    lookup_url_kwarg = "course"

    def get_queryset(self):
        return Course.objects.filter(tenant__slug=self.kwargs["tenant"])
