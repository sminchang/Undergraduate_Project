# CD Guide

> GitHub self-hosted 러너로 배포를 물리는 순서. GitHub 화면 명령과 다르게 해야 하는 곳 위주
> 레포에 `.github/workflows/deploy.yml` 이 있다는 전제 (러너 라벨 `deploy`, 변수 `DEPLOY_DIR`)

## 1. 러너 등록

> GitHub 레포 → Settings → Actions → Runners → New self-hosted runner → Linux / x64

```bash
cd ~
mkdir actions-runner-<repo> && cd actions-runner-<repo>   # 화면은 actions-runner → 레포별로 이름 구분

# 화면의 Download 명령 그대로 실행 (curl, tar)

./config.sh --url <repo-URL> --token <token> \
  --name <runner-name> --labels deploy --unattended       # 화면 config 줄 + 이름·라벨 (라벨 없으면 배포가 안 옴)

# ./run.sh 는 하지 않는다 (터미널 닫으면 꺼짐) → 서비스로 등록
sudo ./svc.sh install
sudo ./svc.sh start
```

---

## 2. 저장소 변수

> GitHub 레포 → Settings → Secrets and variables → Actions → Variables

```text
DEPLOY_DIR = /home/<user-name>/<repo>          # 서버의 레포 경로, 절대경로 (~ 사용 불가)
```

---

## 3. 첫 배포 → 자동 배포

```bash
# 1. GitHub → Actions → Deploy → Run workflow   (처음엔 수동 실행만 열려 있음)

# 2. 성공하면 deploy.yml 의 push 주석 해제 → main 머지
#    on:
#      workflow_dispatch: {}
#      push:
#        branches: [main]

# 3. 이후 main 머지 = 자동 배포
```

---

## 자주 쓰는 명령어

```bash
sudo ~/actions-runner-<repo>/svc.sh status     # 러너 상태

# 러너 삭제
cd ~/actions-runner-<repo>
sudo ./svc.sh stop && sudo ./svc.sh uninstall
./config.sh remove --token <token>             # GitHub 러너 화면 → Remove 에서 토큰
```

## 막힐 때

- 배포가 계속 Queued → 러너에 `deploy` 라벨 없음 (러너 클릭 → Labels 톱니바퀴로 추가)
- `docker.sock permission denied` → 러너 계정 docker 그룹 추가 후 `svc.sh stop && svc.sh start`
- `cd: ~/...: No such file` → `DEPLOY_DIR` 를 절대경로로
