# CD Guide

> GitHub self-hosted 러너 배포 설정 순서. 레포에 `.github/workflows/deploy.yml` 필요 (러너 라벨 `deploy`, 변수 `DEPLOY_DIR`)
> 서버에 레포를 클론해 수동 배포가 되는 상태에서 시작

## 1. 러너 등록 (서버)

> GitHub 레포 → Settings → Actions → Runners → New self-hosted runner → Linux / x64

```bash
mkdir -p ~/actions-runners/<repo> && cd ~/actions-runners/<repo>   # 러너 모음 폴더 아래 레포별 폴더

# 화면의 Download 명령 실행 (curl, tar)

./config.sh --url <repo-URL> --token <token> --labels deploy --unattended   # 화면의 config 명령 뒤에 --labels deploy --unattended 추가

sudo ./svc.sh install                                        # 수동 배포하던 계정으로 서비스 등록 (run.sh 대신)
sudo ./svc.sh start
```

---

## 2. 저장소 변수 (GitHub)

> GitHub 레포 → Settings → Secrets and variables → Actions → Variables

```text
DEPLOY_DIR = /home/<user-name>/<repo>          # 절대경로 (~ 불가)
```

---

## 3. 첫 배포 (GitHub)

> GitHub 레포 → Actions → Deploy → Run workflow

---

## 4. 자동 배포 (로컬)

```yaml
# .github/workflows/deploy.yml 의 push 주석 해제 → main 머지
on:
  workflow_dispatch: {}
  push:
    branches: [main]
```
