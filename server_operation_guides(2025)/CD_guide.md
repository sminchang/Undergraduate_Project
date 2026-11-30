# CD guide

> GitHub self-hosted 러너로 서버(VM)에 Docker Compose 배포를 물리는 순서.
> 레포에는 `.github/workflows/deploy.yml` + `deploy/deploy.sh` 가 들어 있다는 전제 (`/git-ci-cd` 스킬 포맷).
> CI 는 코드(`ci.yml`)만으로 돌아가니 여기서는 다루지 않는다.

## 0. 전체 흐름
1. 레포에 CD 파일 머지 (push 트리거는 꺼진 채로 들어감)
2. 서버: 클론 + `.env` 배치
3. 서버: 러너 등록 (라벨 `deploy`) + 서비스 등록
4. GitHub: 저장소 변수 `DEPLOY_DIR`
5. (DB 데이터가 있으면) 먼저 복원
6. GitHub: Run workflow 로 첫 배포
7. 성공하면 push 트리거 켜기 → 이후 main 머지 = 자동 배포

---

## 1. 서버 준비 (서버당 1회)

#### Docker 권한
```bash
sudo usermod -aG docker $USER                  #러너가 docker 를 쓰려면 필요 (재로그인 후 적용)
```

#### GitHub SSH 키 (서버에서 git clone/fetch 용)
```bash
ssh-keygen -t ed25519 -f ~/.ssh/<key-name>
cat ~/.ssh/<key-name>.pub                      #GitHub → Settings → SSH and GPG keys 에 등록
nano ~/.ssh/config                             #기본 이름(id_ed25519)이 아니면 꼭 지정
# Host github.com
#     HostName github.com
#     User git
#     IdentityFile ~/.ssh/<key-name>
#     IdentitiesOnly yes
ssh -T git@github.com                          #Hi <githubname>! 이 나오면 정상
```

---

## 2. 프로젝트 클론 + .env (프로젝트마다)

#### 서버
```bash
cd ~ && git clone git@github.com:<org>/<repo>.git   #https 주소로 하면 비밀번호를 묻고 실패한다
```

#### 로컬(Windows PowerShell) → 서버로 .env 복사
```powershell
scp -i ~/.ssh/<key-name> .\<repo>.env <user-name>@<server-ip>:~/<repo>/.env   #같은 이름이 있으면 그냥 덮어쓴다
```
- 값 뒤에 `# 설명` 을 붙이지 않는다 (compose 가 값으로 읽을 수 있음) → 설명은 윗줄에
- 포트는 서버 배정값으로 (`WEB_PORT` 등) — 기본값이 다른 서비스와 겹치면 뜨지 않는다

---

## 3. 러너 등록 (프로젝트마다)

GitHub 레포 → Settings → Actions → Runners → **New self-hosted runner** → Linux / x64

```bash
cd ~ && mkdir actions-runner-<repo> && cd actions-runner-<repo>   #레포 폴더 안에 만들지 않는다

#화면의 Download 명령 그대로 (curl ... / tar xzf ...)

#화면의 ./config.sh 줄 끝에 이름·라벨을 붙인다 → 질문 없이 끝남
./config.sh --url https://github.com/<org>/<repo> --token <화면의 토큰> \
  --name <repo>-<서버이름> --labels deploy --unattended

#./run.sh 는 하지 않는다 (터미널 닫으면 꺼짐) → 서비스로 등록
sudo ./svc.sh install && sudo ./svc.sh start
```
- `--unattended` 없이 실행하면 질문이 나온다 → name / **labels(`deploy`)** 만 입력, 나머지는 엔터
- 확인: Runners 목록에 **Idle** + 라벨 `self-hosted, Linux, X64, deploy`
- 라벨을 빼먹었으면: 러너 이름 클릭 → Labels 옆 톱니바퀴 → `deploy` 추가 (재설치 불필요)

---

## 4. 저장소 변수 (프로젝트마다)

GitHub 레포 → Settings → Secrets and variables → Actions → **Variables** → New repository variable

| Name | Value |
|---|---|
| `DEPLOY_DIR` | `/home/<user-name>/<repo>` ← **절대경로** (`~` 는 안 풀린다) |

---

## 5. DB 데이터 먼저 넣기 (덤프가 있을 때만)

> 첫 배포 전에. 앱이 먼저 뜨면 수집기 등이 빈 DB 에 쓰기 시작해 덤프와 겹친다.

```powershell
scp -i ~/.ssh/<key-name> .\<dump>.sql.gz <user-name>@<server-ip>:~/
```
```bash
cd ~/<repo>
set -a; . ./.env; set +a
C="docker compose -f docker-compose.yml -f docker-compose.prod.yml"
$C up -d db                                    #DB 만
$C up --build migrate                          #표 구조만 세우고 끝남
zcat ~/<dump>.sql.gz | $C exec -T db psql -U <db-user> -d <db-name>   #COMMIT 으로 끝나면 성공
```

---

## 6. 첫 배포 → 자동 배포 켜기

1. GitHub 레포 → Actions → **Deploy** → Run workflow (브랜치 main)
2. 초록색이면 `.github/workflows/deploy.yml` 의 주석 두 줄을 푼다 → PR → main 머지
```yaml
on:
  workflow_dispatch: {}
  push:
    branches: [main]
```
3. 이후로는 main 에 머지할 때마다 자동 배포

---

## 7. 운영

```bash
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'      #컨테이너 상태
sudo ~/actions-runner-<repo>/svc.sh status                     #러너 상태
```
- **.env 만 바꿨을 때**: 서버에서 수정(또는 scp) → Actions → Deploy → Run workflow
- **손으로 배포**: `cd ~/<repo> && prev=$(git rev-parse HEAD) && git fetch origin && git checkout --detach origin/main && DEPLOY_PREV=$prev deploy/deploy.sh`
- **실패 시**: 워크플로가 이전 커밋으로 자동 되돌림. 단 DB 마이그레이션이 바뀐 배포는 되돌리지 않음 → 고쳐서 다시 배포

#### 러너 지우기 (서버 회수 등)
```bash
cd ~/actions-runner-<repo>
sudo ./svc.sh stop && sudo ./svc.sh uninstall
./config.sh remove --token <토큰>              #토큰: GitHub 러너 화면 → Remove
```
- 지우지 않고 서버를 없애도 14일 뒤 GitHub 가 오프라인 러너를 정리한다

---

## 자주 막힌 곳

| 증상 | 원인 → 해결 |
|---|---|
| `git clone` 에서 비밀번호를 묻고 실패 | https 주소 → `git@github.com:` 주소로 |
| `Permission denied (publickey)` | 키 이름이 기본값이 아님 → `~/.ssh/config` 에 `IdentityFile` |
| 배포가 계속 Queued | 러너에 `deploy` 라벨 없음 → 톱니바퀴로 추가 |
| 러너가 어느 날 꺼져 있음 | `./run.sh` 로만 띄움 → `svc.sh install/start` |
| `Set the repository variable DEPLOY_DIR` | 저장소 변수 없음 → 4번 |
| `cd: ~/...: No such file` | `DEPLOY_DIR` 에 `~` 사용 → 절대경로로 |
| `permission denied ... docker.sock` | 러너 계정이 docker 그룹 아님 → 1번 후 `svc.sh stop && start` |
| `port is already allocated` / `name already in use` | 같은 서버의 다른 서비스와 포트·컨테이너 이름 충돌 → `.env` 포트를 배정값으로 |
| 빌드 중 private 저장소를 못 받음 | `.env` 에 빌드 토큰(`DOCUMENT_PROCESSOR_KEY` 등) 비어 있음 |
