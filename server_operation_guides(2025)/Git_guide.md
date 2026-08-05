# Git Guide

## 1. 환경 설정

#### Git 설치 및 로컬 계정 설정
```bash
sudo apt update && sudo apt install git -y
git config --global user.name "<name>"
git config --global user.email "<email>"
git config --global init.defaultBranch main
```

#### GitHub SSH 연결
```bash
ssh-keygen -t ed25519 -C "<email>" -f ~/.ssh/<key-name>
cat ~/.ssh/<key-name>.pub                         # 출력된 키를 GitHub SSH Keys에 등록
nano ~/.ssh/config
# Host github.com
#     HostName github.com
#     User git
#     IdentityFile ~/.ssh/<key-name>
```

---

## 2. 초기 설정

### Shared Repository (팀 프로젝트)

> 하나의 저장소에서 브랜치를 나누어 협업하는 흐름

```bash
# 저장소 생성 (최초 1회)
git init
git branch -M main
git remote add origin <github-URL>

touch README.md
git add .
git commit -m "chore: initial commit"
git push -u origin main

# 팀원은 clone으로 참여
git clone <SSH-URL>
```

### Fork & PR (오픈소스 기여)

> 원본 저장소를 복제(fork)한 뒤, 내 저장소에서 작업하고 PR로 기여하는 흐름

```bash
# 1. GitHub에서 원본 저장소 Fork (→ 내 계정에 복사본 생성)

# 2. fork를 clone
git clone <fork-SSH-URL>

# 3. 원본 저장소를 upstream으로 등록
git remote add upstream <upstream-SSH-URL>

# remote 확인: origin=fork, upstream=original
git remote -v
```

---

## 3. 작업 흐름: sync → branch → commit → PR

```bash
# 1. main 최신 상태 동기화
git switch main
git pull <source> main                        # Shared: origin / Fork: upstream
# Fork: git push origin main                 # fork 동기화

# 2. branch — 기능 단위로 main에서 분기
git switch -c <branch-name>

# 3. commit & push
git add .
git commit -m "<prefix>: <title>" -m "<description>"
git push -u origin <branch-name>              # 최초 push 시 -u로 upstream 설정

# 4. GitHub에서 Pull Request 생성
#    Shared: base(origin/main) ← compare(<branch-name>)
#    Fork:   base(upstream/main) ← compare(<branch-name>)
#    Create → 리뷰 승인 → Merge → 원격 브랜치 삭제 (GitHub에서 처리)

# 5. 충돌 발생 시 로컬에서 해결
git switch <branch-name>
git pull <source> main                        # Shared: origin / Fork: upstream
# 충돌 파일에서 마커(<<<<<<< ======= >>>>>>>) 정리
git add .
git commit -m "fix: merge conflict"
git push origin <branch-name>                 # push → PR 자동 반영
```

---

## 자주 쓰는 명령어

```bash
# 상태 확인
git status                                     # 현재 상태
git log --oneline                              # 커밋 히스토리
git branch -vv                                 # 브랜치 upstream 연결 상태
git remote -v                                  # 연결된 원격 저장소

# 원격 동기화
git fetch                                      # 원격 변경사항 다운로드 (반영x)
git fetch --prune                              # + 삭제된 원격 브랜치 정리

# 브랜치 삭제
git branch -d <branch-name>                    # 로컬
git push origin --delete <branch-name>         # 원격

# 임시 저장
git stash                                      # 작업 임시 저장 (stack 구조)
git stash pop                                  # 꺼내기

# 복구
git reset --hard <commit-ID>                   # 특정 시점으로 강제 복구 (주의)

# 태그 (버전 관리)
git tag <v1.0.0>                               # 현재 커밋에 태그
git push origin <v1.0.0>                       # 태그 push
git log <v1.0.0>..<v2.0.0> --oneline           # 버전 간 변경사항 조회
```

## commit message prefix

- `feat:` 새 기능
- `fix:` 버그 수정
- `refactor:` 코드 개선
- `chore:` 설정 변경 (빌드, 패키지 등)
- `docs:` 문서 수정
- `test:` 테스트 추가/수정
