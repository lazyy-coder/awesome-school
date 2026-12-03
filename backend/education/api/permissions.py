from rest_framework.permissions import AllowAny



class PublicAccessMixin:
    permission_classes = [AllowAny]
    authentication_classes = []
