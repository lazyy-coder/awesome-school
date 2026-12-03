# GCP 배포 구성

각 Dockerfile을 Artifact Registry 이미지로 빌드하고, Next.js와 Django를 별도 Cloud Run 서비스로 실행합니다. 웹 서비스와 배치에는 같은 Django 이미지를 사용합니다. PostgreSQL 16은 Cloud SQL에서 운영합니다.

| 구성 | 설정 |
|---|---|
| HTTPS 부하 분산기 | 두 학교 도메인에 인증서를 연결합니다. `/admin`, `/admin/*`, `/api/*`, `/static/*`는 Django 서비스로 보내고 기본 경로는 호스트에 따라 각 학교의 Next.js 서비스로 보냅니다. |
| Next.js 서비스 2개 | 각 서비스에 `DJANGO_API_URL=https://<해당 학교 호스트>/api`를 설정합니다. 어썸스쿨 서비스에는 `HERO_SCHOOL_URL=https://<히어로스쿨 호스트>`도 설정합니다. `ADMIN_URL`의 기본값은 `/admin/`입니다. |
| Django 서비스 | `AWESOME_DOMAIN`과 `HERO_DOMAIN`에 각 학교의 공개 호스트를 설정합니다. Cloud SQL 연결 경로를 사용한다면 `POSTGRES_HOST=/cloudsql/<instance-connection-name>`를 설정합니다. |
| Cloud SQL | Django 서비스와 Django 배치의 서비스 계정에 Cloud SQL Client 권한을 부여하고 두 워크로드에 인스턴스를 연결합니다. `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`를 지정합니다. |
| Secret Manager | `DJANGO_SECRET_KEY`, DB 비밀번호, SMTP 비밀번호를 비밀로 전달합니다. DEBUG는 운영 서비스에서 꺼 둡니다. |
| Cloud Run Job | Django 이미지로 `python manage.py migrate --noinput`을 실행하는 배포용 작업과 `python manage.py send_notices`를 실행하는 발송 작업을 구성합니다. Dockerfile 기본 명령 대신 Job에서 명령과 인자를 지정합니다. |
| Cloud Scheduler | 발송 Job을 5분마다 호출합니다. 호출용 서비스 계정은 해당 Job의 실행 권한을 가집니다. 메일 예약 시각과 발송 대상은 Django에서 결정합니다. |

- [Cloud Run PostgreSQL 연결](https://docs.cloud.google.com/sql/docs/postgres/connect-run)
- [서버리스 Cloud Run HTTPS 부하 분산 설정](https://docs.cloud.google.com/load-balancing/docs/https/setup-global-ext-https-serverless)
- [Cloud Scheduler로 Cloud Run Job 실행](https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule)

## 배포 및 초기 데이터

1. `frontend/`와 `backend/`의 Dockerfile을 각각 빌드해 Artifact Registry에 등록합니다. 프론트 Dockerfile의 기본 빌드는 어썸스쿨이고, `--build-arg SITE_DIR=hero-school` 빌드는 히어로스쿨입니다.
2. Cloud SQL 및 비밀을 설정한 뒤 마이그레이션 작업을 실행하고, 동일 버전의 Next.js와 Django 서비스를 배포합니다. Next.js가 연결할 공개 HTTPS 호스트와 Django의 허용 호스트 설정을 맞춥니다.
3. 과제 시연용 공개 교육은 Django 작업에서 `python manage.py seed_demo --content-only`로 등록합니다. 운영자 그룹과 예시 교육을 만들 수 있습니다.
4. 운영자는 `python manage.py create_operator awesome <운영자 ID>`로 기관별로 생성합니다. 터미널이 연결된 환경에서는 암호를 입력하고, Cloud Run Job에서는 `CLASSBOARD_OPERATOR_PASSWORD`를 Secret Manager에서 일시 주입합니다.
5. 두 기관의 교육·신청 흐름과 Admin 접근을 테스트하고, 발송 예약 작업을 활성화합니다.

## SMTP 설정 및 점검

Django Job에 `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`을 설정합니다. 운영에서는 SMTP 백엔드가 기본이고, 로컬 DEBUG에서는 콘솔 백엔드가 기본입니다. 운영 첫 실행은 승인된 테스트 메일 주소로 확인합니다.

배치 로그는 처리 건수·상태를 기록합니다. DB에서 실패 횟수와 다음 재시도 시각을 보관하며, 관리자 상세에는 예약 및 성공 시각이 표시됩니다.
