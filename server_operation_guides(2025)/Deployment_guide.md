# Deployment Guide

FastAPI + React 프로젝트 실행 가이드

---

## 1. 환경 구축

### Python 런타임
```bash
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update
sudo apt install python3 python3-venv
# 특정 버전: sudo apt install python3.11 python3.11-dev
```

### Node.js 런타임 및 웹 서버
```bash
sudo apt update
sudo apt install nodejs npm    # 빌드용 런타임, 패키지 관리자
sudo apt install nginx         # 웹 서버
```

---

## 2. 의존성 설치

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
nano .env

# 로컬 개발 환경
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (React + Vite)
```bash
cd frontend
npm install

# 로컬 개발 환경
npm run dev -- --host 0.0.0.0 --port 5173 
```

---

## 3. 운영 환경

### Backend - Systemd 서비스
```bash
cd /etc/systemd/system
sudo touch <myapp>.service
sudo nano <myapp>.service
```

```ini
[Unit]
Description=<MyApp>
After=network.target

[Service]
User=<user-name>
Group=<group-name>
WorkingDirectory=</home/xx/Projects/xx/backend>
Environment="<PATH=/home/xx/Projects/xx/backend/.venv/bin>"
ExecStart=</home/xx/Projects/xx/backend/.venv/bin/uvicorn> main:app --host 127.0.0.1 --port <backend-port> --workers <4>
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now <myapp>
```

### Frontend - 빌드 및 배포
```bash
cd frontend
npm run build

sudo mkdir -p /var/www/<myapp>/frontend
sudo cp -r dist/* /var/www/<myapp>/frontend/
```

### Nginx 설정
```bash
cd /etc/nginx/sites-available
sudo touch <myapp>
sudo nano <myapp>
```
```nginx
server {
    listen 80;
    server_name <domain.com>;

    # Frontend (React SPA)
    location / {
        root /var/www/<myapp>/frontend;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API Proxy
    location /api/ {
        proxy_pass http://127.0.0.1:<backend-port>;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/<myapp> /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### HTTPS (Certbot)
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d <domain.com> # 도메인 주소 필수
sudo certbot renew --dry-run    # 자동 갱신 테스트
```

---

## 4. 기타사항

#### 운영 명령어
| 용도 | 명령어 |
|------|--------|
| 백엔드 로그 | `sudo journalctl -u <myapp> -f` |
| 백엔드 재시작 | `sudo systemctl restart <myapp>` |
| Nginx 재시작 | `sudo systemctl reload nginx` |
| 포트 확인 | `sudo ss -tlnp \| grep -E '(8000\|80\|443)'` |

#### 도메인 주소 발급
https://www.duckdns.org/domains 무료 서브 도메인 발급 가능.





