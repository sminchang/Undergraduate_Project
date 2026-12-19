# CD Guide

> GitHub self-hosted 러너 배포 설정 순서. 레포에 `.github/workflows/deploy.yml` 필요 (러너 라벨 `deploy`, 변수 `DEPLOY_DIR`)

## 1. 레포 점검 (서버)

```bash
cd /home/<user-name>/<repo>                                                  # DEPLOY_DIR 로 쓸 경로
docker ps                                                                    # 권한 오류 시 Docker_guide 의 usermod
git fetch --dry-run                                                          # 비밀번호 요구 시 deploy key 등록
git status --porcelain                                                       # 출력 없어야 함
docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q   # .env 값 확인
```

#### deploy key

```bash
ssh-keygen -t ed25519 -f ~/.ssh/deploy_<repo> -N ""          # 레포마다 별도 키
cat ~/.ssh/deploy_<repo>.pub                                 # GitHub 레포 → Settings → Deploy keys 등록
nano ~/.ssh/config
# Host github-<repo>
#     HostName github.com
#     User git
#     IdentityFile ~/.ssh/deploy_<repo>
git remote set-url origin git@github-<repo>:<owner>/<repo>.git
```

---

## 2. 러너 등록 (서버)

> GitHub 레포 → Settings → Actions → Runners → New self-hosted runner → Linux / x64

```bash
mkdir ~/actions-runner-<repo> && cd ~/actions-runner-<repo>   # 레포별 폴더

# 화면의 Download 명령 실행 (curl, tar)

./config.sh --url <repo-URL> --token <token> \
  --name <runner-name> --labels deploy --unattended          # 라벨 deploy 필수

sudo ./svc.sh install                                        # 현재 계정으로 서비스 등록 (run.sh 대신)
sudo ./svc.sh start
```

---

## 3. 저장소 변수 (GitHub)

> GitHub 레포 → Settings → Secrets and variables → Actions → Variables

```text
DEPLOY_DIR = /home/<user-name>/<repo>          # 절대경로 (~ 불가)
```

---

## 4. 첫 배포 (GitHub)

> GitHub 레포 → Actions → Deploy → Run workflow

---

## 5. 자동 배포 (로컬)

```yaml
# .github/workflows/deploy.yml 의 push 주석 해제 → main 머지
on:
  workflow_dispatch: {}
  push:
    branches: [main]
```
