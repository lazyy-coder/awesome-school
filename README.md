# 어썸스쿨 · 히어로스쿨

어썸스쿨에서는 교육을 선택해 신청하고 접수 번호를 받습니다. 히어로스쿨에서는 찾아가는 교육 프로그램을 분야별로 살펴보고 공식 상세 페이지로 이동합니다. 두 서비스는 각자의 도메인과 화면을 사용하고, 교육과 신청을 관리하는 Django 백엔드와 PostgreSQL을 공유합니다.

| 서비스     | 공개 데모                                                   | 로컬                                                     | 이용 흐름                                     |
| ---------- | ----------------------------------------------------------- | -------------------------------------------------------- | --------------------------------------------- |
| 어썸스쿨   | [교육 신청](https://awesome-school-demo.duckdns.org/)       | [awesome.localhost:8080](http://awesome.localhost:8080/) | 모아·이음 교육 상세 → 신청서 제출 → 접수 번호 |
| 히어로스쿨 | [찾아가는 교육](https://hero-school-demo.duckdns.org/visit) | [hero.localhost:8080](http://hero.localhost:8080/visit)  | 분야별 프로그램 목록 → 공식 상세 페이지       |

## 현재 배포 구성

교육 도입을 검토하는 기관 담당자가 프로그램을 살펴보고 신청하는 B2B 이용 흐름을 기준으로, 초기에는 조회와 신청이 동시에 몰리는 일이 드물 것으로 예상했습니다. 이 예상 규모에 맞춰 두 서비스의 프런트엔드와 공용 백엔드, 데이터베이스를 **Linux VM 한 대**에서 운영하도록 설계했습니다.

현재 데모는 GCP 서울 리전의 Compute Engine VM을 사용합니다. AWS 배포안에서는 서울 리전의 EC2 한 대가 같은 역할을 합니다. 이 저장소의 Compose는 Nginx, Next.js, Django, PostgreSQL을 각각 하나씩 실행합니다. Nginx가 페이지 요청의 원래 호스트를 전달하면 Next.js가 도메인에 맞는 화면을 선택합니다. [Compose 서비스](compose.yaml) · [도메인별 라우팅](nginx/templates/default.conf.template) · [공통 경로](nginx/proxy.conf)

```mermaid
flowchart TB
    A["어썸스쿨 도메인"]
    H["히어로스쿨 도메인"]

    subgraph VM["단일 호스트 · 현재 GCP VM 또는 AWS 배포 시 EC2"]
        N["Nginx · HTTPS 처리 및 요청 분기"]
        subgraph FRONT["Next.js 앱 하나 · 프런트엔드 컨테이너 1개"]
            R["Host 기준 페이지 라우팅"]
            AF["어썸스쿨 · 교육 조회 및 신청"]
            HF["히어로스쿨 · 프로그램 안내"]
        end
        B["공유 백엔드 · Gunicorn / Django"]
        DB[("PostgreSQL 16")]
        V["Docker 볼륨 · database"]

        N -->|"페이지 요청 · Host 전달"| R
        R -->|"어썸스쿨 도메인"| AF
        R -->|"히어로스쿨 도메인"| HF
        N -->|"두 도메인의 /admin/ · /api/ · /static/"| B
        AF -->|"내부 API · /api/tenants/awesome/…"| B
        B --> DB
        DB --> V
    end

    A -->|HTTPS| N
    H -->|HTTPS| N
```

어썸스쿨의 `/`에서는 교육 목록과 신청 화면으로 이동하고, 히어로스쿨의 `/`는 같은 도메인의 `/visit`으로 이동합니다. `/courses/moa/apply`는 어썸스쿨에서, `/visit`은 히어로스쿨에서 열립니다. 같은 경로를 다른 서비스 도메인에서 열면 404를 반환합니다. [Next.js 라우팅](frontend/proxy.js) · [배포 구성도 이미지](docs/diagrams/01-system-architecture.png) · [데이터 모델 ERD](docs/diagrams/02-entity-relationships.png)

## 로컬 실행

Docker와 Docker Compose를 설치한 뒤 프로젝트 루트에서 실행합니다.

```sh
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_demo --password classboard-demo-local
```

위 표의 로컬 주소를 엽니다. 도메인이 열리지 않으면 hosts 파일에 `127.0.0.1 awesome.localhost hero.localhost`를 추가합니다. 관리자 화면은 각 도메인의 `/admin/`입니다. 위 명령으로 **로컬 데모 계정을 처음 생성**하면 ID는 각각 `awesome-staff`, `hero-staff`이고 암호는 `classboard-demo-local`입니다.

서비스별 응답과 백엔드 테스트는 다음 명령으로 확인할 수 있습니다.

```sh
curl --resolve awesome.localhost:8080:127.0.0.1 http://awesome.localhost:8080/api/tenants/
curl --resolve hero.localhost:8080:127.0.0.1 http://hero.localhost:8080/api/tenants/
node --test frontend/tests/domain-routing.mjs
docker compose exec backend python manage.py test education
docker compose exec backend python manage.py makemigrations --check --dry-run
```

## 사용 기술

| 영역            | 기술                                          | 역할                                                                     |
| --------------- | --------------------------------------------- | ------------------------------------------------------------------------ |
| 화면            | Next.js 16, React 19                          | 서비스별 페이지 렌더링, 어썸스쿨 신청 폼과 내부 API 호출                 |
| API·운영자 화면 | Django 5.2, Django REST Framework, Gunicorn   | 교육·신청 API, 서비스별 권한 검사, Django Admin과 WSGI 실행              |
| 저장소          | PostgreSQL 16                                 | 서비스·교육·신청·운영자 배정·안내 메일 예약 저장                         |
| 배포            | Docker Compose, Nginx                         | 단일 VM에서 컨테이너 실행, HTTPS 처리, 호스트·경로별 라우팅              |
| 내보내기        | openpyxl, Google OAuth 2.0, Google Sheets API | 선택한 서비스와 필터에 맞춰 Excel 다운로드 또는 운영자 Drive에 시트 생성 |

## 설계 의도

**단일 VM의 운영 비용과 장애 범위.** 컨테이너가 호스트의 CPU와 메모리를 공유하므로 서버 한 대의 비용으로 두 서비스를 운영할 수 있습니다. 다만 한 서비스의 부하가 다른 서비스의 응답에 영향을 줄 수 있고, 호스트 장애가 발생하면 두 서비스가 함께 중단됩니다. [AWS 배포 절차와 GCP 비교](docs/aws.md)

**접수와 메일 발송.** 같은 교육에 같은 제출 키로 재시도하면 기존 접수 번호를 반환합니다. 최초 접수 때 신청과 메일 예약을 한 트랜잭션에 저장하므로 신청자는 메일 발송을 기다리지 않고 접수 번호를 받습니다. 예약 시각은 연락 가능일 오전 10시(한국 시간)이며, 그 이후 발송 작업이 대상 메일을 처리합니다. [신청 처리 흐름도](docs/diagrams/03-application-lifecycle.png)

## 운영

### 서울 리전 월 예상 비용

서울 리전에서 두 서비스를 Linux VM 한 대로 운영하는 월 예상액입니다. 2026년 12월 3일 공개 정가, 월 730시간, 공인 IPv4 한 개 기준이며 금액은 미국 달러(USD)입니다.

| 운영 구성       |    월 합계 | 인스턴스    | 메모리 | 디스크 사양          | VM 요금 | 디스크 요금 | IPv4 요금 |
| --------------- | ---------: | ----------- | -----: | -------------------- | ------: | ----------: | --------: |
| GCP · 현재 데모 | **$12.01** | `e2-micro`  |  1 GiB | `pd-standard` 10 GiB |   $7.84 |       $0.52 |     $3.65 |
| GCP · 권장 배포 | **$41.53** | `e2-medium` |  4 GiB | `pd-balanced` 50 GiB |  $31.38 |       $6.50 |     $3.65 |
| AWS · 권장 배포 | **$46.17** | `t3.medium` |  4 GiB | EBS `gp3` 50 GiB     |  $37.96 |       $4.56 |     $3.65 |

<details>
<summary>서울 리전 단가와 계산 방법</summary>

월 합계는 VM 시간당 단가 × 730시간, 디스크 GiB당 월 단가 × 용량, 공인 IPv4 시간당 $0.005 × 730시간을 더해 센트 단위로 반올림한 값입니다.

| 인스턴스    | 리전              | VM 시간당 단가 | 디스크 GiB당 월 단가 |
| ----------- | ----------------- | -------------: | -------------------: |
| `e2-micro`  | `asia-northeast3` |   $0.010745715 |               $0.052 |
| `e2-medium` | `asia-northeast3` |    $0.04298286 |                $0.13 |
| `t3.medium` | `ap-northeast-2`  |         $0.052 |              $0.0912 |

</details>

권장 사양은 저트래픽 환경에서 공유 Next.js 앱, Django, PostgreSQL을 함께 실행할 메모리와 OS·배포 이미지·로그·DB를 저장할 공간을 고려한 시작점입니다. 배포 중 메모리 부족으로 빌드나 컨테이너가 종료되면 빌드를 분리하거나 메모리를 늘리고, 디스크는 DB·로그 증가량과 다음 배포에 필요한 여유 공간을 기준으로 조정합니다. 금액은 할인 전·세전이며 백업, 인터넷 송신, AWS T3 추가 CPU 크레딧 비용은 별도입니다.

GCP 단가는 가격표에서 Seoul을 선택해 확인할 수 있습니다. [Compute Engine](https://cloud.google.com/products/compute/pricing/general-purpose) · [Persistent Disk](https://cloud.google.com/compute/disks-image-pricing) · [공인 IPv4](https://cloud.google.com/vpc/network-pricing#ipaddress)

AWS 컴퓨팅과 디스크 단가는 서울 리전 가격표의 Linux 온디맨드 `t3.medium`와 EBS `gp3` 기본 스토리지 항목을 사용했습니다. [EC2·EBS 서울 가격표 (CSV)](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-northeast-2/index.csv) · [공인 IPv4](https://aws.amazon.com/vpc/pricing/)

### 운영 문서

- [AWS EC2 배포와 운영](docs/aws.md) — 도메인·인증서 준비부터 서비스 기동, 운영자 생성, SMTP·Google 시트 연동, 배포 검증까지
- [GCP Compute Engine 배포](docs/gcp.md) — 현재 데모 사양과 단일 VM에서 두 서비스를 실행하는 방법
