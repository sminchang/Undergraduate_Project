# CD Guide

> 레포에 `.github/workflows/deploy.yml` + `deploy/deploy.sh` 가 있다는 전제 (self-hosted 러너 + Docker Compose)

## 1. 서버 준비 (최초 1회)

```bash
sudo usermod -aG docker $USER                  # 러너가 docker 를 쓸 권한

ssh-keygen -t ed25519 -f ~/.ssh/<key-name>     # GitHub 접근용 키
cat ~/.ssh/<key-name>.pub                      # 출력된 키를 GitHub SSH Keys에 등록
nano ~/.ssh/config
# Host github.com
#     HostName github.com
#     User git
#     IdentityFile ~/.ssh/<key-name>
ssh -T git@github.com                          # Hi <githubname>! 이면 정상
```

---

## 2. 프로젝트 배치

```bash
# 서버
cd ~
git clone <SSH-URL>                            # https 주소는 비밀번호를 묻고 실패
```

```powershell
# 로컬(PowerShell) → 서버로 .env 복사 (있으면 덮어씀)
scp -i ~/.ssh/<key-name> .\<repo>.env <user-name>@<server-ip>:~/<repo>/.env
```

---

## 3. 러너 등록

> GitHub 레포 → Settings → Actions → Runners → New self-hosted runner → Linux / x64

```bash
cd ~
mkdir actions-runner-<repo> && cd actions-runner-<repo>   # 레포 폴더 밖에 만든다

# 화면의 Download 명령 그대로 실행 (curl, tar)

./config.sh --url <repo-URL> --token <token> \
  --name <runner-name> --labels deploy --unattended       # 화면의 config 줄 + 이름·라벨

sudo ./svc.sh install                          # ./run.sh 대신 서비스로 등록
sudo ./svc.sh start
```

---

## 4. 저장소 변수

> GitHub 레포 → Settings → Secrets and variables → Actions → Variables

```text
DEPLOY_DIR = /home/<user-name>/<repo>          # 절대경로 (~ 사용 불가)
```

---

## 5. 첫 배포 → 자동 배포

```bash
# 1. GitHub → Actions → Deploy → Run workflow

# 2. 성공하면 deploy.yml 의 push 주석 해제 → PR → main 머지
#    on:
#      workflow_dispatch: {}
#      push:
#        branches: [main]

# 3. 이후 main 머지 = 자동 배포
```

---

## 자주 쓰는 명령어

```bash
# 상태 확인
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'   # 컨테이너
sudo ~/actions-runner-<repo>/svc.sh status                 # 러너

# .env 만 바꿨을 때
# 서버에서 수정(또는 scp) → Actions → Deploy → Run workflow

# DB 덤프 넣기 (첫 배포 전, DB 와 표 구조만 먼저)
set -a; . ./.env; set +a
C="docker compose -f docker-compose.yml -f docker-compose.prod.yml"
$C up -d db
$C up --build migrate
zcat ~/<dump>.sql.gz | $C exec -T db psql -U <db-user> -d <db-name>

# 러너 삭제
sudo ./svc.sh stop && sudo ./svc.sh uninstall
./config.sh remove --token <token>             # GitHub 러너 화면 → Remove 에서 토큰
```

## 막힐 때

- 배포가 계속 Queued → 러너에 `deploy` 라벨 없음 (러너 클릭 → Labels 톱니바퀴)
- `Permission denied (publickey)` → `~/.ssh/config` 의 IdentityFile 확인
- `docker.sock permission denied` → docker 그룹 추가 후 `svc.sh stop && svc.sh start`
- `port is already allocated` → `.env` 포트를 서버 배정값으로
