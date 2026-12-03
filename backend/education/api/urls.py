from django.urls import path

from . import applications, courses, tenants

urlpatterns = [
    path("tenants/", tenants.TenantList.as_view()),
    path("tenants/<slug:tenant>/", tenants.TenantDetail.as_view()),
    path("tenants/<slug:tenant>/courses/", courses.CourseList.as_view()),
    path("tenants/<slug:tenant>/courses/<slug:course>/", courses.CourseDetail.as_view()),
    path("tenants/<slug:tenant>/courses/<slug:course>/applications/", applications.ApplicationCreate.as_view()),
    path("tenants/<slug:tenant>/applications/", applications.ApplicationList.as_view()),
]
