from datetime import datetime

from rest_framework import serializers

from education.models import Application
from education.services.notices import SEOUL


class ApplicationInput(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ["name", "email", "address", "contact_date"]

    def validate_contact_date(self, date):
        if date < datetime.now(SEOUL).date():
            raise serializers.ValidationError("오늘 또는 이후 날짜를 선택해 주세요.")
        return date


class ApplicationOutput(serializers.ModelSerializer):
    course = serializers.SlugRelatedField(read_only=True, slug_field="slug")

    class Meta:
        model = Application
        fields = ["id", "course", "name", "email", "address", "contact_date", "status", "created_at"]
