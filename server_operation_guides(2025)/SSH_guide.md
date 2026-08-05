# SSH guide

## SSH - 암호키 방식
### 로컬측(키 생성)
```bash
ssh-keygen -t ed25519 -f ~/.ssh/<key-name>                         #SSH 키 생성 (추가 설정 스킵)
ssh-copy-id -i ~/.ssh/<key-name>.pub <user-name>@<server-ip>       #원격측에 SSH 공개키 복사(#원격측 계정 PW 입력)
## 기본 key-name 사용 시
  #ssh-keygen -t ed25519
  #ssh-copy-id -i ~/.ssh/id_ed25519.pub <user-name>@<server-ip>

move "<download-path>\<ssh-keyname>.pem" "$env:USERPROFILE\.ssh\<ssh-keyname>.pem"  #AWS 사용 시, 다운로드 받아서 .ssh로 옮기기

ssh -i ~/.ssh/<key-name> <user-name>@<server-ip>                                    #로컬에서 SSH 암호키로 서버 접근

ls -al ~/.ssh                                                                       #생성한 키 목록 확인
```
### 원격측(키 복사)
```bash
nano ~/.ssh/authorized_keys                 #복사된 공개키 목록 확인
```

## SSH - 계정 로그인 방식
 ```bash
ssh <user-name>@<server-ip>                 # OS 계정으로 접속
#(->PW 입력)
```

---

## VSCode 연결

### WSL(windows+VM) 연결
1. `wsl --install` 설치 -> `wsl` 실행 -> wsl 계정 등록
2. VSCode에서 'WSL' 확장 설치
3. Ctrl + Shift + P → WSL: Connect to WSL 선택

### remote SSH 연결
1. VSCode에서 'Remote - SSH' 확장 설치
2. Ctrl + Shift + P → Remote-SSH: Connect to Host... 선택
3. `ssh -i ~/.ssh/<key-name> <user-name>@<server-ip>` 입력
4. 설정 파일 선택: C:\Users\user\.ssh\config


## 기타
### .env 파일 전송
```bash
chmod 400 <key-name>.pem                                                     #권한 제한
scp -i <key-name>.pem <project-dir>/.env <user-name>@<server-ip>:~/<project-dir>/.env #(명령어 오타 주의)
``` 


