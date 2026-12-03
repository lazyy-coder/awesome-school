# AWS EC2에 두 서비스 배포하기

이 절차는 어썸스쿨과 히어로스쿨을 새 Linux EC2 인스턴스 한 대에 배포하는 방법입니다. 공개 데모에서 확인한 GCP Compute Engine VM에 해당하는 AWS 자원이 EC2 인스턴스입니다. VM을 제공하는 클라우드가 바뀌어도 두 도메인, 네 컨테이너, 서비스별 데이터 접근 방식은 그대로 사용할 수 있습니다. [현재 배포 구성도](../README.md#현재-배포-구성) · [Compute Engine 인스턴스](https://docs.cloud.google.com/compute/docs/instances) · [Amazon EC2 인스턴스](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html)

## 서울 리전 단일 EC2 구성

서울(`ap-northeast-2`)에서 두 서비스를 함께 운영할 때의 권장 시작 사양은 Linux 온디맨드 `t3.medium` 한 대(2 vCPU, 메모리 4 GiB), EBS `gp3` 50 GiB, 공인 IPv4 한 개입니다. 월 730시간 기준 컴퓨팅 $37.96, 디스크 $4.56, IPv4 $3.65로 **월 약 $46.17**입니다. [월 비용 산식과 공식 단가](../README.md#서울-리전-월-예상-비용) · [GCP 단일 VM 구성](gcp.md)

EC2 한 대에서 Nginx가 두 도메인의 HTTPS 요청을 받고, 공유 Next.js 앱과 Django가 같은 Compose 네트워크에서 동작합니다. PostgreSQL의 Docker 볼륨은 호스트 디스크를 사용합니다. 메일 발송은 같은 백엔드 컨테이너에서 관리 명령으로 실행합니다.

## 1. 인스턴스와 HTTPS 준비

1. 서울 리전에서 위 사양으로 EC2를 생성하고 루트 볼륨을 50 GiB `gp3`로 지정합니다. EC2에 Docker Engine과 Docker Compose **2.24.4 이상**을 설치하고 저장소를 복사합니다. 아래 명령은 EC2의 저장소 루트에서 실행합니다. 배포용 설정은 기본 Compose 파일 위에 EC2 설정을 겹쳐 적용합니다. [기본 구성](../compose.yaml) · [EC2 구성](../compose.ec2.yaml)
2. 두 서비스의 DNS 레코드가 같은 EC2 공인 주소를 가리키도록 준비합니다. 보안 그룹에서 웹 요청에 TCP 80·443을 허용합니다. 호스트에 공개되는 웹 포트는 Nginx가 사용하고, 앱과 DB는 Compose 내부망에서 통신합니다. [EC2 보안 그룹](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-security-groups.html)
3. 첫 기동 전에 각 도메인의 유효한 인증서와 개인 키를 준비합니다. 아래 예시의 `/srv/service-tls`가 컨테이너에 읽기 전용으로 마운트됩니다. 파일이 심볼릭 링크라면 링크 대상도 마운트 안에서 읽을 수 있어야 합니다. [인증서 설정](../nginx/ec2/awesome/cert.conf)

```text
/srv/service-tls/
├── awesome/
│   ├── fullchain.pem
│   └── privkey.pem
└── hero/
    ├── fullchain.pem
    └── privkey.pem
```

일반 HTTP 요청은 HTTPS로 리디렉션됩니다. ACME의 HTTP 인증을 사용하는 경우 검증 파일은 호스트의 `/var/www/acme/.well-known/acme-challenge/`에 둡니다. 갱신한 인증서를 반영하려면 배포 환경에서 `docker compose exec nginx nginx -t`로 설정을 확인하고 `docker compose exec nginx nginx -s reload`를 실행합니다. [HTTP·ACME 설정](../nginx/ec2/https.conf.template)

## 2. 운영 환경과 컨테이너 기동

저장소 루트의 Git 제외 파일 `.env`에 아래 값을 설정합니다. 호스트 이름에는 프로토콜과 포트를 붙이지 않습니다. 기존 PostgreSQL 볼륨을 연결할 때는 DB에 이미 설정된 암호를 사용합니다.

| 변수 | 값 |
|---|---|
| `AWESOME_DOMAIN`, `HERO_DOMAIN` | 각 서비스의 실제 도메인 |
| `TLS_CERT_DIR` | 인증서 상위 디렉터리의 절대 경로. 위 예시에서는 `/srv/service-tls` |
| `DJANGO_SECRET_KEY` | 배포 전용 Django 비밀 키 |
| `POSTGRES_PASSWORD` | PostgreSQL의 `education` 사용자 암호 |

```sh
export COMPOSE_FILE=compose.yaml:compose.ec2.yaml
docker compose config --quiet
docker compose build
docker compose up -d db
docker compose run --rm backend python manage.py migrate --noinput
docker compose up -d
docker compose ps
```

같은 셸에서 이어서 실행합니다. 새 셸에서는 `COMPOSE_FILE`을 다시 설정합니다. EC2 설정은 Django 디버그를 끄고, Nginx가 호스트의 80·443을 수신하게 합니다. DB 데이터는 `database` 볼륨에 보관됩니다. 기존 두 프런트엔드를 통합 버전으로 갱신할 때는 `docker compose up -d --force-recreate nginx`로 새 프록시 설정을 로드합니다. 두 도메인의 동작을 확인한 뒤 이전 프런트엔드 컨테이너를 정리합니다. 기존 GCP 데이터를 AWS로 이전할 때는 PostgreSQL 백업을 별도로 복원하고 신청 건수와 운영자 배정을 확인한 뒤 서비스 도메인을 전환합니다.

## 3. 초기 데이터와 운영자

시연용 교육과 운영자 그룹을 등록한 후 서비스별 계정을 만듭니다. 아래 ID는 예시이며, 암호는 생성 명령의 프롬프트에서 입력합니다.

```sh
docker compose exec backend python manage.py seed_demo --content-only
docker compose exec backend python manage.py create_operator awesome awesome-admin
docker compose exec backend python manage.py create_operator hero hero-admin
```

한 운영자가 두 서비스를 담당하면 기존 계정에 배정을 추가합니다. 예를 들어 다음 명령을 실행한 뒤 `awesome-admin`은 히어로스쿨 도메인에서도 해당 서비스의 신청을 관리할 수 있습니다.

```sh
docker compose exec backend python manage.py create_operator hero awesome-admin --assign-existing
```

## 4. 예약 메일과 Google 시트

**예약 메일.** 운영 환경은 SMTP를 사용합니다. `.env`에 `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`을 지정하고 `docker compose up -d --no-deps backend`로 반영합니다. 다음은 운영자가 호스트 crontab에 등록할 **5분 주기 예시**입니다. 저장소와 Docker 실행 파일의 경로를 실제 경로로 바꿉니다.

```cron
*/5 * * * * cd /srv/awesome-school && /usr/bin/docker compose -f compose.yaml -f compose.ec2.yaml exec -T backend python manage.py send_notices
```

명령은 실행 시점에 발송할 예약만 처리하고 결과별 건수를 출력합니다. 신청자의 연락 가능일 오전 10시(한국 시간)가 지나면 다음 실행에서 발송 대상이 됩니다. 관리자 화면에서 예약 시각과 발송 상태를 확인할 수 있습니다.

**Google 시트.** Google Cloud 프로젝트에서 Sheets API를 활성화하고 웹 애플리케이션용 OAuth 클라이언트를 만듭니다. 동의 화면에 `https://www.googleapis.com/auth/drive.file` 범위를 설정하고, 외부 앱을 테스트 모드로 사용하면 운영자의 Google 계정을 테스트 사용자에 등록합니다. [Google Sheets API 설정](https://console.cloud.google.com/apis/library/sheets.googleapis.com) · [OAuth 웹 서버 가이드](https://developers.google.com/identity/protocols/oauth2/web-server)

각 운영 도메인의 `https://<도메인>/admin/education/application/google/callback/`을 승인된 리디렉션 URI에 등록합니다. 관리자 신청 목록에서도 정확한 URI를 복사할 수 있습니다. 로컬 기본값은 `http://localhost:8080/oauth/google/awesome/`와 `http://localhost:8080/oauth/google/hero/`입니다. `.env`에 `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`을 설정하고 백엔드 컨테이너를 다시 생성합니다.

운영자가 **Google 시트로 열기**를 선택하면 현재 서비스와 목록 필터에 해당하는 신청이 운영자 Drive의 새 시트에 기록됩니다. 승인 요청은 10분간 유효합니다. Excel 다운로드에는 Google 설정이 필요하지 않습니다.

## 5. 배포 확인

EC2 호스트에서 다음 명령을 실행합니다. 두 호스트 이름은 실행 중인 Nginx 컨테이너의 환경에서 읽습니다.

```sh
awesome_host=$(docker compose exec -T nginx printenv AWESOME_DOMAIN)
hero_host=$(docker compose exec -T nginx printenv HERO_DOMAIN)
curl -fsS "https://${awesome_host}/api/tenants/"
curl -fsS "https://${hero_host}/api/tenants/"
```

첫 응답의 목록에는 `awesome` 한 건, 두 번째에는 `hero` 한 건이 있어야 합니다. 브라우저에서 어썸스쿨의 교육 상세와 히어로스쿨의 `/visit`을 열고, 각 도메인의 `/admin/`에서 담당 서비스의 신청만 보이는지 확인합니다.

| 공개 경로 | 어썸스쿨 | 히어로스쿨 |
|---|---|---|
| `/` | 200 · 교육 신청 홈 | 307 · 같은 도메인의 `/visit`으로 이동 |
| `/courses/moa/apply` | 200 · 모아 교육 신청서 | 404 |
| `/visit` | 404 | 200 · 찾아가는 교육 |
| `/admin/` (로그아웃 상태) | 302 · 관리자 로그인 | 302 · 관리자 로그인 |
