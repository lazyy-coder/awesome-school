from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "교육 신청 운영"
admin.site.index_title = "신청 관리"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("education.api.urls")),
]
