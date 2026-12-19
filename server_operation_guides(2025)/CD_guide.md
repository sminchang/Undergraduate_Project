# CD Guide

> GitHub self-hosted 러너로 배포를 물리는 순서. GitHub 화면 명령과 다르게 해야 하는 곳 위주
> 레포에 `.github/workflows/deploy.yml` 이 있다는 전제 (러너 라벨 `deploy`, 변수 `DEPLOY_DIR`)
>
> 실행 위치 — **[서버]** 배포 서버(러너를 돌릴 계정으로 SSH 접속) · **[GitHub]** 레포 웹 화면 · **[로컬]** 내 개발 PC

```text
[로컬] main 머지 → [GitHub] Deploy 작업 생성
→ [서버] 러너가 작업을 받아 감(서버가 GitHub로 접속, 포트 개방 불필요)
→ DEPLOY_DIR 클론을 그 커밋으로 checkout → deploy/deploy.sh → docker compose up --wait
→ 실패하면 이전 커밋으로 되돌림(마이그레이션이 바뀐 배포는 제외)
```

---

## 0. 서버 준비 [서버]

```bash
D=/home/<user-name>/<repo>                    # DEPLOY_DIR 로 쓸 경로

docker ps > /dev/null && echo DOCKER_OK       # 실패 → Docker_guide 의 usermod 후 재접속
git -C $D fetch --dry-run && echo FETCH_OK    # 비밀번호를 물으면 안 됨 → 아래 deploy key
git -C $D status --porcelain                  # 출력이 없어야 함 (로컬 수정은 checkout 을 막는다)
cd $D && docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q && echo ENV_OK

# 이미 떠 있는 스택이 있으면, 그 스택을 올린 폴더가 $D 여야 함 (다르면 컨테이너 이름 충돌)
docker inspect <container-name> --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}'
```

### deploy key (FETCH_OK 가 안 나올 때)

> 레포 하나만 읽는 키. GitHub 는 같은 키를 두 레포에 못 붙이므로 레포마다 따로 만든다

```bash
# [서버]
ssh-keygen -t ed25519 -f ~/.ssh/deploy_<repo> -N ""
cat ~/.ssh/deploy_<repo>.pub
# → [GitHub] 레포 → Settings → Deploy keys → Add deploy key (Allow write access 끔)

# [서버] ~/.ssh/config 에 레포별 별칭
# Host github-<repo>
#     HostName github.com
#     User git
#     IdentityFile ~/.ssh/deploy_<repo>
git -C $D remote set-url origin git@github-<repo>:<owner>/<repo>.git
git -C $D fetch --dry-run && echo FETCH_OK
```

---

## 1. 러너 등록 [GitHub] → [서버]

> [GitHub] 레포 → Settings → Actions → Runners → New self-hosted runner → Linux / x64
> 화면의 토큰은 1시간 뒤 만료된다

```bash
# [서버] — 0번을 통과한 그 계정으로
cd ~
mkdir actions-runner-<repo> && cd actions-runner-<repo>   # 화면은 actions-runner → 레포별로 이름 구분

# 화면의 Download 명령 그대로 실행 (curl, tar)

./config.sh --url <repo-URL> --token <token> \
  --name <runner-name> --labels deploy --unattended       # 화면 config 줄 + 이름·라벨 (라벨 없으면 배포가 안 옴)

# ./run.sh 는 하지 않는다 (터미널 닫으면 꺼짐) → 서비스로 등록
sudo ./svc.sh install       # sudo 를 친 계정으로 돈다 → 이 계정에 docker·git 권한이 있어야 함
sudo ./svc.sh start
```

[GitHub] Runners 화면에 러너가 **Idle** 로 보이면 연결된 것.

---

## 2. 저장소 변수 [GitHub]

> 레포 → Settings → Secrets and variables → Actions → Variables

```text
DEPLOY_DIR = /home/<user-name>/<repo>          # 서버의 레포 경로, 절대경로 (~ 사용 불가)
```

---

## 3. 첫 배포 [GitHub]

1. Actions → Deploy → **Run workflow** (처음엔 수동 실행만 열려 있다)
2. 실패하면 Actions 의 단계별 로그를 보고, [서버] 에서 `docker compose -f docker-compose.yml -f docker-compose.prod.yml ps`

## 4. 자동 배포 켜기 [로컬]

`.github/workflows/deploy.yml` 의 push 주석을 풀고 PR → main 머지. **이 머지가 첫 자동 배포가 된다.**

```yaml
on:
  workflow_dispatch: {}
  push:
    branches: [main]
```

이후 main 머지 = 자동 배포.

---

## 운영

```bash
# .env 를 바꿨을 때: [서버] .env 수정 → [GitHub] Actions → Deploy → Run workflow
#   (바뀐 설정을 쓰는 컨테이너만 다시 만들어진다)

# [서버] 러너 상태
sudo ~/actions-runner-<repo>/svc.sh status

# [서버] 러너 삭제
cd ~/actions-runner-<repo>
sudo ./svc.sh stop && sudo ./svc.sh uninstall
./config.sh remove --token <token>             # [GitHub] Runners → 러너 → Remove 에서 토큰
```

## 막힐 때

| 증상 | 원인 → 조치 |
|---|---|
| 배포가 계속 Queued | 러너에 `deploy` 라벨 없음 또는 러너 Offline → 러너 클릭 → Labels 톱니바퀴로 추가 / [서버] `svc.sh status` |
| `docker.sock permission denied` | 러너 계정이 docker 그룹이 아님 → 그룹 추가 후 `svc.sh stop && svc.sh start` (서비스는 재시작해야 그룹이 반영됨) |
| `cd: ~/...: No such file` | `DEPLOY_DIR` 를 절대경로로 |
| `Permission denied (publickey)` / `could not read Username` | 서버가 GitHub 에 인증 못 함 → 0번 deploy key |
| `container name ... is already in use` | 떠 있는 스택이 다른 폴더에서 올라옴 → `DEPLOY_DIR` 를 그 폴더로, 또는 옛 스택을 그 폴더에서 내리고 다시 |
| 빌드 중 비공개 저장소 접근 실패 | [서버] `.env` 에 빌드 토큰(예: `DOCUMENT_PROCESSOR_KEY`)이 비었거나 만료 |
