import base64
import hashlib
import json
import re
import secrets
import time
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from .excel import HEADERS

SCOPE = "https://www.googleapis.com/auth/drive.file"
SESSION_KEY = "google_sheet_export"


class SheetsError(Exception):
    pass


def callback_uri(request):
    absolute = request.build_absolute_uri(reverse("admin:education_google_callback"))
    url = urlsplit(absolute)
    if settings.DEBUG and url.scheme == "http" and request.school_slug:
        return f"http://localhost:{url.port or 80}/oauth/google/{request.school_slug}/"
    return absolute


def authorize(request):
    if not settings.GOOGLE_OAUTH_CLIENT_ID or not settings.GOOGLE_OAUTH_CLIENT_SECRET:
        raise SheetsError("Google 연결 설정이 필요합니다. 서버에 Google OAuth 웹 클라이언트를 등록해 주세요.")
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    pending = {
        "state": secrets.token_urlsafe(32), "verifier": verifier,
        "user": request.user.pk, "tenant": request.staff_tenant.pk,
        "host": request.get_host(), "redirect_uri": callback_uri(request),
        "query": request.GET.urlencode(), "expires": time.time() + 600,
    }
    request.session[SESSION_KEY] = pending
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID, "response_type": "code",
        "redirect_uri": pending["redirect_uri"], "scope": SCOPE, "state": pending["state"],
        "prompt": "select_account", "code_challenge_method": "S256", "code_challenge": challenge,
    })


def consume_request(request):
    pending = request.session.get(SESSION_KEY)
    state = request.GET.get("state", "")
    if (not pending or not secrets.compare_digest(pending["state"].encode(), state.encode())
            or pending["user"] != request.user.pk or pending["tenant"] != request.staff_tenant.pk
            or pending["host"] != request.get_host() or pending["expires"] < time.time()):
        raise SheetsError("Google 연결 요청이 만료되었거나 일치하지 않습니다. 신청 목록에서 다시 시작해 주세요.")
    del request.session[SESSION_KEY]
    return pending


@sensitive_variables()
def post_google(host, path, body, headers):
    connection = HTTPSConnection(host, timeout=15)
    try:
        connection.request("POST", path, body=body, headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            if response.status == 403:
                raise SheetsError("Sheets API 활성화 상태와 Google 계정의 파일 생성 권한을 확인해 주세요.")
            if response.status == 429:
                raise SheetsError("Google 요청 한도에 도달했습니다. 잠시 후 다시 시도해 주세요.")
            raise SheetsError(f"Google 요청에 실패했습니다 (HTTP {response.status}). 계정 연결 설정을 확인해 주세요.")
        result = json.load(response)
        if not isinstance(result, dict):
            raise ValueError
        return result
    except (OSError, HTTPException, ValueError) as exc:
        raise SheetsError("Google 응답을 확인하지 못했습니다. Google Drive에서 생성 여부를 확인해 주세요.") from exc
    finally:
        connection.close()


@sensitive_variables()
def create_sheet(code, pending, applications, school):
    token = post_google("oauth2.googleapis.com", "/token", urlencode({
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID, "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
        "code": code, "code_verifier": pending["verifier"], "grant_type": "authorization_code",
        "redirect_uri": pending["redirect_uri"],
    }), {"Content-Type": "application/x-www-form-urlencoded"})
    if not token.get("access_token") or SCOPE not in token.get("scope", SCOPE).split():
        raise SheetsError("Google 파일 생성 권한을 허용한 뒤 다시 시도해 주세요.")

    def row(values):
        return {"values": [{"userEnteredValue": {"stringValue": str(value)}} for value in values]}

    rows = [row(HEADERS)]
    for item in applications.iterator(chunk_size=1000):
        rows.append(row((item.pk, item.course.title, item.name, item.email, item.contact_date, item.get_status_display())))
    # Create the document and its cells in one write so an upload failure cannot leave a blank export.
    body = {
        "properties": {"title": f"{school.name} 교육 신청 {timezone.localdate()}"},
        "sheets": [{"properties": {"title": "교육 신청", "gridProperties": {
            "rowCount": max(2, len(rows)), "columnCount": len(HEADERS), "frozenRowCount": 1}},
            "data": [{"rowData": rows}]}],
    }
    result = post_google("sheets.googleapis.com", "/v4/spreadsheets?fields=spreadsheetId",
                         json.dumps(body, ensure_ascii=False).encode(), {
                             "Content-Type": "application/json", "Authorization": "Bearer " + token["access_token"],
                         })
    sheet_id = result.get("spreadsheetId")
    if not isinstance(sheet_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", sheet_id):
        raise SheetsError("생성된 문서 주소를 확인하지 못했습니다. Google Drive를 확인해 주세요.")
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
