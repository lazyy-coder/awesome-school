from rest_framework import serializers

from education.models import Tenant


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ["slug", "name", "headline", "home_intro"]


class TenantDetailSerializer(TenantSerializer):
    class Meta(TenantSerializer.Meta):
        fields = [*TenantSerializer.Meta.fields, "contact_email"]
