from copy import copy

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.options import IncorrectLookupParameters
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect, QueryDict
from django.urls import path, reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from . import google_sheets
from .excel import application_workbook
from .models import Application
from .services.notices import reschedule_notice


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "course", "name", "contact_date", "status", "mail_status", "created_at")
    list_filter = (("course", admin.RelatedOnlyFieldListFilter), "status")
    list_per_page = 30
    readonly_fields = ("course", "created_at", "mail_status", "scheduled_at", "sent_at")
    change_list_template = "admin/education/application/change_list.html"

    def get_queryset(self, request):
        return Application.objects.filter(course__tenant=request.staff_tenant).select_related("course__tenant", "notice")

    def has_module_permission(self, request):
        return request.staff_tenant is not None and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return self.in_scope(request, obj) and super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return self.in_scope(request, obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return self.in_scope(request, obj) and super().has_delete_permission(request, obj)

    def has_add_permission(self, request):
        return False

    def in_scope(self, request, obj):
        tenant = request.staff_tenant
        return tenant is not None and (obj is None or obj.course.tenant_id == tenant.pk)

    @admin.display(description="안내 메일")
    def mail_status(self, obj):
        notice = getattr(obj, "notice", None)
        return notice.get_status_display() if notice else None

    @admin.display(description="발송 예약 시각")
    def scheduled_at(self, obj):
        notice = getattr(obj, "notice", None)
        return timezone.localtime(notice.scheduled_at) if notice else None

    @admin.display(description="발송 성공 시각")
    def sent_at(self, obj):
        notice = getattr(obj, "notice", None)
        return timezone.localtime(notice.sent_at) if notice and notice.sent_at else None

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "contact_date" in form.changed_data:
            reschedule_notice(obj)

    def can_export(self, request):
        return self.has_view_permission(request) and request.user.has_perm("education.export_application")

    def get_urls(self):
        return [path("google/callback/", never_cache(require_GET(self.google_callback)),
                     name="education_google_callback")] + super().get_urls()

    def google_callback(self, request):
        back = reverse("admin:education_application_changelist")
        if not self.admin_site.has_permission(request):
            return HttpResponseRedirect(back)
        if not self.can_export(request):
            raise PermissionDenied
        try:
            pending = google_sheets.consume_request(request)
            if pending["query"]:
                back += "?" + pending["query"]
            if request.GET.get("error") == "access_denied":
                self.message_user(request, "Google 연결을 취소했습니다.", level=messages.INFO)
                return HttpResponseRedirect(back)
            if request.GET.get("error") or not request.GET.get("code"):
                raise google_sheets.SheetsError("Google 계정 연결을 완료하지 못했습니다. 다시 시도해 주세요.")
            filtered = copy(request)
            filtered.GET = QueryDict(pending["query"])
            queryset = self.get_changelist_instance(filtered).queryset
            url = google_sheets.create_sheet(request.GET["code"], pending, queryset, request.staff_tenant)
            return HttpResponseRedirect(url)
        except IncorrectLookupParameters:
            self.message_user(request, "필터가 올바르지 않습니다.", level=messages.ERROR)
        except google_sheets.SheetsError as error:
            self.message_user(request, str(error), level=messages.ERROR)
        return HttpResponseRedirect(back)

    def changelist_view(self, request, extra_context=None):
        can_export = self.can_export(request)
        if request.method == "POST" and ("_export" in request.POST or "_google" in request.POST):
            if not can_export:
                raise PermissionDenied
            try:
                queryset = self.get_changelist_instance(request).queryset
                if "_google" in request.POST:
                    return HttpResponseRedirect(google_sheets.authorize(request))
                return application_workbook(queryset, request.staff_tenant.slug)
            except IncorrectLookupParameters:
                self.message_user(request, "필터가 올바르지 않습니다.", level=messages.ERROR)
            except google_sheets.SheetsError as error:
                self.message_user(request, str(error), level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
        return super().changelist_view(request, extra_context={
            **(extra_context or {}), "can_export": can_export,
            "google_enabled": bool(settings.GOOGLE_OAUTH_CLIENT_ID and settings.GOOGLE_OAUTH_CLIENT_SECRET),
            "google_callback_uri": google_sheets.callback_uri(request) if can_export else "",
        })
