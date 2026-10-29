# docker guide

## Docker 설치
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo apt install docker-compose

sudo systemctl enable docker                   #재부팅 시 도커 자동 실행 설정                  
sudo systemctl start docker                    #도커 데몬 실행(백그라운드)

sudo usermod -aG docker $USER                  #현재 로그인된 리눅스 계정에 docker 실행 권한 부여
newgrp docker                                  #재로그인 (터미널마다 매번 해줘야 권한 적용)
```

## 로컬 패키징

#### 프로젝트 내 다음 파일 생성
- requirements.txt
- .dockerignore
- Dockerfile

#### Docker 이미지 build & push
```bash
## GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)   #write/read/delete:packages 옵션 선택
export CR_PAT=<Personal Access Token>                                                   #github https 토큰 생성
echo $CR_PAT | docker login ghcr.io -u <githubname> --password-stdin            #토큰 기반 로그인

docker build -f <Dockerfile-path> -t ghcr.io/<githubname>/<dockerImage-name>:<v0.0.0> . #이미지 빌드
docker push ghcr.io/<githubname>/<dockerImage-name>:<v0.0.0>                            #푸시
```

## 서버 배포

#### SSH 원격 접속
```bash
ssh -i RSA-key.pem <user-name>@<server-ip>
```

#### Docker 이미지 pull & run
```bash
docker pull <dockerhub-username>/<dockerImage-name>

docker run -d --restart=always \
  -p 80:8000 \
  --env-file .env \
  --name <new-container-name> \
  <dockerhub-username>/<dockerImage-name>

# 서버(EC2 보안그룹에서) 80 포트 열기
```

## 기타

### 도커 이미지/컨테이너 관리
``` bash
docker images                            #도커 이미지 조회
docker rmi <username>/<dockerImage-name> #도커 이미지 삭제
docker image prune                       #<none>:<none> 이미지 삭제

docker ps -a                             #도커 컨테이너 조회
docker logs <container-name>             #도커 컨테이너 로그 확인(배포 상태 확인)
docker exec -it <container-name> bash    #도커 컨테이너 터미널 접속

docker stop <container-name>             #도커 컨테이너 중지
docker rm <container-name>               #도커 컨테이너 삭제
```















