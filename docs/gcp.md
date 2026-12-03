# GCP Compute Engine에 두 서비스 배포하기

공개 데모는 서울 리전의 Compute Engine VM 한 대를 사용합니다. 2026년 12월 3일 확인한 사양은 `asia-northeast3-a`의 `e2-micro`(메모리 1 GiB)와 10 GiB `pd-standard` 디스크입니다. 두 도메인이 같은 공인 IPv4를 공유합니다. 이 사양을 월 730시간 사용하면 기본 인프라 비용은 **월 약 12.01 USD**입니다. [비용 산식과 공개 단가](../README.md#서울-리전-월-예상-비용)

## 단일 VM 구성

| 자원 | 사용 방식 |
|---|---|
| Compute Engine VM 1대 | Docker Compose가 Nginx, 공유 Next.js 앱, Django, PostgreSQL을 실행합니다. |
| 호스트 디스크 1개 | 운영체제, 컨테이너 이미지와 PostgreSQL의 `database` 볼륨이 같은 디스크를 사용합니다. |
| 공인 IPv4 1개 | 두 도메인이 같은 주소를 가리킵니다. Nginx가 HTTPS를 처리하고 페이지 요청을 공통 프런트엔드에 전달하면 Next.js가 도메인에 맞는 화면을 선택합니다. |

## 기존 데모의 프런트엔드 갱신

메모리 1 GiB인 데모 VM에서는 빌드가 웹 요청과 메모리를 두고 경쟁합니다. 이 환경에서는 빌드 머신에서 커밋 기준으로 `linux/amd64` 이미지를 만든 뒤 VM으로 전송합니다.

```sh
release=$(git rev-parse --short HEAD)
docker buildx build --platform linux/amd64 --load \
  -t "classboard-schools-frontend:${release}" ./frontend
docker save "classboard-schools-frontend:${release}" | gzip > "frontend-${release}.tar.gz"
```

1. VM의 `/opt/classboard`에서 현재 Compose 파일과 Nginx 템플릿을 백업하고 실행 중인 이미지 태그를 기록합니다. 이미지 아카이브와 같은 커밋의 `compose.yaml`, `compose.ec2.yaml`, `nginx/templates/default.conf.template`을 준비합니다.
2. VM에서 `docker load -i frontend-<커밋>.tar.gz`를 실행합니다. 데모 전용 `compose.images.yaml`의 `frontend.image`에 전송한 이미지 태그를 설정합니다. 두 프런트엔드를 처음 통합할 때는 이 파일의 기존 `awesome-frontend`, `hero-frontend` 항목을 `frontend` 하나로 교체합니다. DB와 백엔드는 기존 이미지 태그를 사용합니다.
3. `/opt/classboard`에서 아래 명령으로 새 프런트엔드를 먼저 시작합니다. Nginx 설정 검사가 성공하면 두 도메인의 트래픽을 전환합니다.

```sh
export COMPOSE_FILE=compose.yaml:compose.ec2.yaml:compose.images.yaml
docker compose config --quiet
docker compose up -d --no-build --no-deps --pull never frontend
docker compose run --rm --no-deps nginx nginx -t
docker compose up -d --no-build --no-deps --pull never --force-recreate nginx
```

4. 외부에서 HTTPS로 두 도메인의 페이지와 API를 검사합니다. 전환에 실패하면 백업한 설정 파일과 직전 이미지 태그를 복원하고 해당 프런트엔드와 Nginx를 다시 기동합니다. 두 서비스가 정상 응답하면 교체된 프런트엔드 컨테이너만 정리합니다. [공개 경로별 기대 응답](aws.md#5-배포-확인)

## 데모 백업과 복구

**배포 설정에 포함된 보호 조치.** Nginx가 HTTPS 요청을 받고 PostgreSQL은 Compose 내부망에서만 연결을 받습니다. 컨테이너에는 자동 재시작 정책이 설정되어 있고, DB 파일은 Docker 볼륨에 저장되므로 컨테이너를 교체해도 유지됩니다. 이 볼륨은 VM의 10 GiB 디스크에 있으므로 디스크 손실에 대비하려면 다른 저장소에 복사본이 필요합니다. [운영용 Compose](../compose.ec2.yaml)

**데모에 권장하는 운영 방법**

1. 매일 PostgreSQL의 `pg_dump`로 신청·운영자 데이터를 백업하고, 서울 리전의 비공개 Cloud Storage 버킷에 날짜별로 보관합니다. 최근 7일치를 유지하는 것을 시연용 기준으로 삼고, 백업 파일을 읽을 수 있는 계정은 복구 담당자로 제한합니다. 성공한 백업 사이가 24시간이라면 장애 시 마지막 백업 이후 최대 하루치 신청을 잃을 수 있습니다. [PostgreSQL 백업과 복구](https://www.postgresql.org/docs/16/backup-dump.html)
2. 첫 백업 후와 DB 구조를 변경한 뒤에는 별도의 임시 DB에 복원합니다. 서비스별 신청 건수와 운영자 배정이 백업 시점과 일치하는지 확인하고, 실제 복원에 걸린 시간을 기록합니다. 이때 운영 메일 발송 작업은 실행하지 않습니다.
3. 두 공개 도메인의 HTTPS 응답, 최근 백업 성공 시각, VM의 남은 디스크 공간을 확인할 수 있도록 알림을 설정합니다. 네 컨테이너가 메모리 1 GiB를 공유하므로 메모리 부족에 따른 재시작이 반복되면 사양을 재검토합니다.

**추가 비용 예시.** 7개 백업본을 합친 월평균 과금 용량을 1 GiB로 가정하면 서울 Standard 저장료는 월 $0.023입니다. 기본 인프라를 더한 예산은 월 약 $12.04이며, 요청·전송량, 세금, 실제 보관 용량에 따라 청구액이 달라집니다. [Cloud Storage 서울 요금](https://cloud.google.com/storage/pricing)

## 새 배포 권장 사양

낮은 트래픽에서 두 서비스를 계속 운영할 때는 `e2-medium` 한 대(공유 코어 2 vCPU, 메모리 4 GiB)와 50 GiB 영역 균형 영구 디스크(`pd-balanced`)를 시작점으로 권장합니다. 공유 Next.js 앱과 Django·PostgreSQL이 메모리를 공유하며, 디스크에는 OS와 이미지뿐 아니라 DB와 로그도 기록됩니다. 서울에서 월 730시간 기준 컴퓨팅 $31.38, 디스크 $6.50, IPv4 $3.65로 **월 약 $41.53**입니다. [사양별 비용 비교](../README.md#서울-리전-월-예상-비용)

## 같은 구성을 재현하는 방법

1. 서울 리전에 위 권장 사양의 Linux VM 한 대를 준비하고 Docker Engine과 Docker Compose 2.24.4 이상을 설치합니다. 두 도메인의 DNS를 VM의 외부 IP에 연결하고 VPC 방화벽에서 해당 VM의 웹 포트 80·443을 허용합니다.
2. 저장소를 VM에 복사하고 두 도메인의 인증서와 운영용 `.env`를 준비합니다. `compose.yaml`에 `compose.ec2.yaml`을 겹쳐 적용합니다. 이 추가 파일은 Linux 호스트의 HTTPS 포트, 인증서 마운트, 재시작 정책을 지정하므로 Compute Engine에서도 그대로 사용할 수 있습니다. [호스트 및 인증서 준비](aws.md#1-인스턴스와-https-준비)
3. 저장소 루트에서 Compose 설정을 검증한 뒤 이미지를 빌드하고 DB를 기동합니다. 마이그레이션을 적용한 뒤 전체 서비스를 시작하고 초기 데이터와 운영자를 생성합니다. [기동 명령](aws.md#2-운영-환경과-컨테이너-기동) · [초기 데이터와 운영자](aws.md#3-초기-데이터와-운영자)
4. 두 도메인의 공개 API와 관리자 화면을 확인합니다. 예약 메일이 필요하면 같은 VM의 cron 또는 systemd 타이머에서 백엔드의 `send_notices` 명령을 주기적으로 호출합니다. [메일·Google 시트 설정](aws.md#4-예약-메일과-google-시트) · [도메인별 검증](aws.md#5-배포-확인)
