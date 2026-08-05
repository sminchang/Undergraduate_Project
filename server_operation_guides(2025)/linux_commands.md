# Linux 기본 명령어 가이드

## 파일/디렉토리 관리
```bash
pwd                              # 현재 디렉토리 경로 출력
ls                               # 파일/디렉토리 목록
ls -la                           # 숨김 파일 포함 전체 목록
cd /path/to/dir                  # 디렉토리 이동

touch file.txt                   # 빈 파일 생성
mkdir dirname                    # 디렉토리 생성

cp file1.txt file2.txt           # 파일 복사
cp -r dir1 dir2                  # 디렉토리 복사 (재귀적)

mv file1.txt file2.txt           # 파일 이름 변경
mv file.txt /path/               # 파일 이동

rm file.txt                      # 파일 삭제
rm -r dirname                    # 디렉토리 삭제 (재귀적)
rm -rf dirname                   # 강제 삭제 (주의!)

cat file.txt                     # 파일 내용 조회
nano file.txt                    # 파일 편집기 
```

## 시스템 관리
```bash

## 자원 관리
df -h                            # 디스크 사용량
free -h                          # 메모리 사용량
htop                             # 개선된 프로세스 모니터링 (설치 필요)
du -sh directory/                # 디렉토리 크기

## 프로세스 관리
ps                               # 현재 쉘의 프로세스
ps aux                           # 모든 프로세스 상세 정보
ps aux | grep nginx              # 특정 프로세스 검색
kill PID                         # 프로세스 종료
kill -9 PID                      # 프로세스 강제 종료

## 네트워크 관리
ping google.com                  # 네트워크 연결 테스트
curl https://api.example.com     # URL 요청
wget https://example.com/file    # 파일 다운로드
ip route                         # 게이트웨이 정보
ip addr                          # 네트워크 인터페이스 정보
ss -tuln                         # 열린 포트 확인
```

## 권한 관리
```bash
## 계정 관리
sudo useradd username              # 사용자 추가
sudo passwd username               # 비밀번호 설정
sudo userdel username              # 사용자 삭제
sudo usermod -aG group username    # 그룹에 사용자 추가
groups username                    # 사용자가 속한 그룹 확인

## 소유자 관리
chown user file.txt              # 소유자 변경
chown user:group file.txt        # 소유자와 그룹 변경
chown -R user:group directory/   # 디렉토리 전체 변경

## 접근 권한 관리
chmod 755 file.sh      # rwxr-xr-x 권한 설정
chmod +x file.sh       # 실행 권한 추가
chmod -x file.sh       # 실행 권한 제거
chmod u+x file.sh      # 소유자에게 실행 권한 추가
chmod g+w file.txt     # 그룹에게 쓰기 권한 추가
chmod o-r file.txt     # 기타 사용자 읽기 권한 제거
```

### 권한 숫자 의미
- 읽기(4) + 쓰기(2) + 실행(1) = 7  → rwx (모든 권한)
- 읽기(4) + 쓰기(2)           = 6  → rw- (읽기+쓰기)
- 읽기(4)         + 실행(1)   = 5  → r-x (읽기+실행)
- 읽기(4)                     = 4  → r-- (읽기만)
- 권한 없음                   = 0  → --- (권한 없음)
- 예: 755 = rwxr-xr-x (소유자:7, 그룹:5, 기타:5)

## 프로세스 실행
```bash
## 서비스 관리 (systemd)
## 서비스는 .service 파일로 등록 후 사용 가능
sudo systemctl start service_name      # 서비스 시작
sudo systemctl stop service_name       # 서비스 중지
sudo systemctl restart service_name    # 서비스 재시작
sudo systemctl status service_name     # 서비스 상태 확인
sudo systemctl enable service_name     # 부팅 시 자동 시작 설정
sudo systemctl disable service_name    # 부팅 시 자동 시작 해제

## 리다이렉션
command > file.txt        # 출력을 파일로 저장 (덮어쓰기)
command >> file.txt       # 출력을 파일에 추가
command 2> error.log      # 에러만 파일로 저장
command &> all.log        # 출력과 에러 모두 저장

## 백그라운드 실행
nohup <command> &         # 터미널 종료 후에도 계속 실행
jobs                      # 백그라운드 작업 목록
fg %1                     # 작업을 포그라운드로 가져오기
```

## 파일 압축 및 해제
```bash
tar -cvf archive.tar files/       # tar 파일 생성
tar -czvf archive.tar.gz files/   # gzip 압축 tar 생성
tar -xvf archive.tar              # tar 파일 해제
tar -xzvf archive.tar.gz          # gzip 압축 tar 해제
tar -tvf archive.tar              # tar 파일 내용 보기

zip archive.zip file1 file2       # zip 파일 생성
zip -r archive.zip directory/     # 디렉토리 압축
unzip archive.zip                 # zip 파일 해제
unzip -l archive.zip              # zip 파일 내용 보기
```
