# 어썸스쿨과 히어로스쿨

하나의 Docker Compose에서 두 학교를 독립된 도메인과 Next.js 서비스로 운영합니다. Nginx가 도메인에 따라 프론트를 선택하고 두 사이트는 Django와 PostgreSQL을 공유합니다.

| 테넌트 | 로컬 주소 | 이용 흐름 |
|---|---|---|
| 어썸스쿨 (`awesome`) | http://awesome.localhost:8080 | 교육 목록 → 모아 또는 이음 상세 → 신청 → 접수 번호 |
| 히어로스쿨 (`hero`) | http://hero.localhost:8080 | 찾아가는 교육 → 분야별 프로그램 → 공식 상세 페이지 |

모아와 이음은 어썸스쿨의 교육입니다. 교육 목록 아래에서 히어로스쿨의 `/visit`으로 이동할 수 있습니다. 이 페이지는 [공식 찾아가는 교육](https://hero-school.net/visit/)을 참고해 프로그램과 아이콘을 소개합니다.

## 로컬 실행

```sh
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_demo --password classboard-demo-local
```

운영자 화면은 각 사이트의 `/admin/`입니다. 로컬 계정은 `awesome-staff`와 `hero-staff`이며 최초 생성할 때 위 암호가 적용됩니다. 웹 포트만 루프백에 공개합니다. 브라우저가 위 호스트를 해석하지 못하면 hosts 파일에 두 이름을 127.0.0.1로 등록합니다.

기본 프로젝트 이름은 `classboard-schools`입니다. 이전 `classboard` 프로젝트의 데이터 볼륨은 별도로 유지됩니다. 기존 볼륨에 초기화를 실행하면 두 학교와 교육이 추가됩니다. 예전 모아·이음 데모 기관의 신청과 운영자 소속은 원래 테넌트에 유지됩니다. 새 학교 운영자에게 기존 신청을 자동으로 이관하지 않습니다.

## 요청 및 데이터 범위

- Nginx는 등록된 호스트에서 프론트 요청을 분기하고 `/admin/`, `/static/`, `/api/`를 Django에 전달합니다. 외부의 미등록 호스트는 404로 처리합니다.
- Django는 공개 요청의 호스트를 학교에 매핑합니다. 공개 기관 목록과 경로의 테넌트, 관리자 접근을 해당 학교로 제한합니다. 학교를 지정하는 요청 헤더나 폼 필드는 사용하지 않습니다.
- 어썸스쿨의 신청 폼은 같은 도메인의 Next.js 제출 경로로 보냅니다. Next.js는 내부 API `/api/tenants/awesome/courses/{course}/applications/`를 호출합니다. 브라우저는 교육 식별자만 지정합니다. 같은 요청 식별자로 재시도하면 기존 접수 번호를 받습니다.
- 신청과 안내 메일 예약은 같이 저장합니다. 연락 가능일 오전 10시(한국 시간) 이후 `python manage.py send_notices` 작업이 발송합니다. 이전과 같이 로컬 기본값은 콘솔 메일입니다. 관리자에서 교육·상태로 필터링하고, **엑셀로 내보내기**를 누르면 현재 필터에 맞는 모든 신청을 .xlsx 파일로 다운로드합니다. 이 파일은 Google Sheets에서도 가져올 수 있습니다.

## Google 시트로 열기

학교 운영자가 신청 목록에서 **Google 시트로 열기**를 누르고 Google 계정을 선택하면 해당 계정의 Drive에 새 스프레드시트가 생성됩니다. 엑셀 다운로드와 동일한 학교·필터·여섯 개 열을 적용합니다. Google 계정 승인 후 문서가 열립니다.

1. [Google Cloud Console](https://console.cloud.google.com/apis/library/sheets.googleapis.com)에서 프로젝트의 Google Sheets API를 활성화합니다.
2. Google Auth Platform에서 동의 화면을 설정하고 범위에 `https://www.googleapis.com/auth/drive.file`을 추가합니다. 외부 앱의 테스트 모드에서는 사용할 Google 계정을 테스트 사용자에 등록합니다.
3. **웹 애플리케이션** 유형의 OAuth 클라이언트를 생성합니다. 승인된 리디렉션 URI는 관리자 신청 목록의 연결 설정 안내에서 복사할 수 있습니다. 기본 로컬 주소는 `http://localhost:8080/oauth/google/awesome/`와 `http://localhost:8080/oauth/google/hero/`입니다. 운영 환경에서는 각 학교의 HTTPS 도메인 뒤에 `/admin/education/application/google/callback/`을 붙여 등록합니다.
4. 프로젝트의 Git 제외 파일 `.env`에 `GOOGLE_OAUTH_CLIENT_ID`와 `GOOGLE_OAUTH_CLIENT_SECRET`을 설정하고 `docker compose up -d --no-deps backend`를 실행합니다. 설정이 없으면 신청 목록에 연결 설정 안내가 표시되고 엑셀 다운로드는 계속 사용할 수 있습니다.

Google 연결 요청은 10분 동안 유효합니다. 같은 브라우저 세션에서 다시 시작하면 최신 요청을 사용합니다. 서버는 문서를 생성하는 요청 동안에만 액세스 토큰을 사용합니다. [Google 웹 서버 OAuth 가이드](https://developers.google.com/identity/protocols/oauth2/web-server)

## EC2 운영

Docker Compose 2.24.4 이상에서 `compose.ec2.yaml`을 함께 사용합니다. 두 도메인의 DNS를 EC2 주소에 연결하고 웹 인바운드 포트 80·443을 엽니다. PostgreSQL과 앱 서버는 Compose 내부에서 통신합니다.

1. 프로젝트의 `.env`에 `AWESOME_DOMAIN`, `HERO_DOMAIN`을 포트 없는 실제 호스트명으로, `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`를 운영용 비밀값으로 지정합니다. 기존 PostgreSQL 볼륨에는 실제 DB 계정과 일치하는 비밀번호가 필요합니다.
2. `TLS_CERT_DIR`에 인증서 디렉터리의 절대 경로를 지정합니다. 그 안에 각 도메인의 `awesome/fullchain.pem`, `awesome/privkey.pem`, `hero/fullchain.pem`, `hero/privkey.pem`을 둡니다. 인증서 갱신 후 Nginx를 reload합니다.
3. 아래 명령으로 실행하고 운영자 암호를 설정합니다. 운영 구성은 HTTPS를 사용하고 Django 디버그를 끕니다.

```sh
export COMPOSE_FILE=compose.yaml:compose.ec2.yaml
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_demo --content-only
docker compose exec backend python manage.py create_operator awesome awesome-admin
docker compose exec backend python manage.py create_operator hero hero-admin
```

기존 운영자에게 서비스를 추가하려면 `docker compose exec backend python manage.py create_operator hero awesome-admin --assign-existing`를 실행합니다. 이 예에서 `awesome-admin`은 두 서비스의 도메인에서 각각 로그인할 수 있으며, 각 관리자 화면과 내보내기에는 해당 서비스의 신청만 표시됩니다.

메일 운영 시 `.env`에 SMTP 설정을 입력하고 EC2의 타이머나 cron에서 같은 Compose 프로젝트의 `docker compose exec -T backend python manage.py send_notices`를 주기적으로 실행합니다. SMTP 환경 변수는 [메일 설정 안내](docs/gcp.md#smtp-설정-및-점검)에 있습니다.

## 검증

```sh
docker compose config --quiet
docker compose exec backend python manage.py test education
docker compose exec backend python manage.py makemigrations --check --dry-run
curl --resolve awesome.localhost:8080:127.0.0.1 http://awesome.localhost:8080/api/tenants/
curl --resolve hero.localhost:8080:127.0.0.1 http://hero.localhost:8080/api/tenants/
```

각 API 응답에는 요청한 학교 하나만 표시됩니다. 두 프론트의 프로덕션 빌드는 `docker compose build awesome-frontend hero-frontend`로 확인할 수 있습니다.
