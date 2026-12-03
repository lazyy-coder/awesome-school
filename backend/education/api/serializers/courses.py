from rest_framework import serializers

from education.models import Course


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["slug", "title", "summary", "curriculum", "image_url"]
