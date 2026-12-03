from uuid import UUID

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from education.models import Application, Course
from education.services.applications import submit_application

from .permissions import PublicAccessMixin
from .serializers.applications import ApplicationInput


class ApplicationCreate(PublicAccessMixin, generics.GenericAPIView):
    serializer_class = ApplicationInput

    def post(self, request, tenant, course):
        item = get_object_or_404(Course, tenant__slug=tenant, slug=course)
        key = request.headers.get("Idempotency-Key")
        if key is not None:
            try:
                key = UUID(key)
            except ValueError:
                raise ValidationError({"detail": "잘못된 신청 요청 식별자입니다."})
            existing = Application.objects.filter(course=item, submission_key=key).first()
            if existing:
                return Response({"id": existing.pk}, status=status.HTTP_201_CREATED)
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        application = submit_application(item, form.validated_data, key)
        return Response({"id": application.pk}, status=status.HTTP_201_CREATED)

