# linux DB guide

## postgreSQL

### 설치 및 실행
```bash
sudo apt install postgresql postgresql-contrib                  #리눅스 배포판 패키지 저장소에 접속하여 postgresql 다운로드
sudo systemctl enable postgresql                                #서버 재부팅 시 자동 시작 설정
sudo systemctl start postgresql                                 #백그라운드에서 시스템 프로그램 실행

# wsl 환경 systemctl 활성화
sudo nano /etc/wsl.conf
#아래 내용 추가
#[boot]
#systemd=true

```

### 네트워크 보안 설정
```bash
sudo -u postgres nano /etc/postgresql/*/main/postgresql.conf    #listen_addresses = '*'로 수정
sudo nano /etc/postgresql/*/main/pg_hba.conf                    #host    all    all    0.0.0.0/0    md5 추가 (접근 허용할 IP 설정)
sudo systemctl restart postgresql                               #DBMS 재실행
#pg_hba.conf에서 0.0.0.0/0은 로컬 환경에서만, 배포 시 서버 ip만 설정하는 것을 권장한다.
```

### 계정 설정
```bash
sudo -u postgres psql                                       #postgres(master 계정)로 psql 접근
CREATE USER <user-name> WITH PASSWORD '<password>';         #사용자 계정 생성
#ALTER USER <user-name> WITH PASSWORD '<new_password>';     #계정 비밀번호 변경
GRANT ALL PRIVILEGES ON DATABASE <db-name> TO <user-name>;  #계정에 DB 접근 권한 부여
\c <db-name>                                                #DB 연결
GRANT ALL ON SCHEMA <schema-name> TO <user-name>;           #계정에 schema 접근 권한 부여
```

### DB 생성 
```bash
sudo -u postgres psql                                                 #psql 접근

CREATE DATABASE <db-name>;                                            #DB 생성
\c <db-name>                                                          #DB 연결

CREATE SCHEMA <schema-name>;                                          #schema 생성

#-(csv 디렉토리 커널에서 실행)- 
for f in *.csv; do   iconv -f CP949 -t UTF-8 "$f" -o "${f}.tmp" && mv "${f}.tmp" "$f"; done       #csv 인코딩 방식 UTF-8로 통일
cp -r --no-preserve=mode <dataset-dir> /tmp/<dataset-dir>                                         #파일권한 문제로 tmp에 복사
#----------------------------

SET search_path TO <schema-name>;                                     #schema 연결
\cd /tmp/<dataset-dir>
\i init.sql                                                           #DDL 생성
\i import.sql                                                         #data 푸시
## import.sql 내용: \copy <table-name>(<column-name, ..>) FROM '/tmp/<dataset-dir>' WITH (FORMAT csv, HEADER true);
## serial 컬럼: ddl 정의 시 첫 컬럼으로 정의, copy 시 serial 컬럼명 생략


## 삭제 관련
\c <db-name>                          #DB 연결
DROP SCHEMA <schema_name> CASCADE;    #스키마 삭제
DROP DATABASE <db-name>;              #DB 삭제
```

---

## DBeaver
DBeaver는 RDBMS 자체가 아닌, 기존 RDBMS들이 활용가능한 통합 GUI를 제공한다.<br>
서버 환경에는 보통 GUI가 없기 때문에 DB 확인할 때 편리하다.  
### client 설정(windows)
  1. 인터넷에서 DBeaver를 설치한다.
  2. 새 데이터베이스 연결(ctrl+shift+N)에서 서버의 protocol, ip, port, databaseName, Username, password등을 입력하고 연결한다.



















































