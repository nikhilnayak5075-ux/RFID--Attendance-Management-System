# RFID Access Control System

A Python Flask web dashboard for an RFID-based access-control system.

## Features

- RFID card registration
- RFID UID scanning
- Access granted/denied decision
- Active/blocked card status
- Access event log
- SQLite database
- REST API endpoint for real RFID hardware
- Responsive dashboard
- Docker deployment
- GitHub-ready project structure

## Project structure

```text
rfid-access-system/
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── .env.example
├── README.md
├── data/
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    ├── base.html
    └── dashboard.html
```

## Run locally in VS Code

### 1. Create virtual environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install packages

```bash
pip install -r requirements.txt
```

### 3. Start the server

```bash
python app.py
```

Open:

http://127.0.0.1:5000

The application creates `data/rfid.db` automatically.

## Demo RFID cards

| UID | Holder | Status |
|---|---|---|
| A1B2C3D4 | Rahul Sharma | Active |
| E5F6G7H8 | Priya Singh | Active |
| DEMO0001 | Demo User | Blocked |

Try scanning `A1B2C3D4` from the dashboard.

## Docker deployment

Build and start:

```bash
docker compose up --build -d
```

Open:

http://localhost:5000

Stop:

```bash
docker compose down
```

The SQLite database is stored in the Docker volume `rfid_data`.

## Connecting real RFID hardware

The web application exposes:

```text
POST /api/scan
Content-Type: application/json
```

Example payload:

```json
{
  "uid": "A1B2C3D4"
}
```

Example response:

```json
{
  "ok": true,
  "uid": "A1B2C3D4",
  "result": "Granted",
  "action": "ENTRY",
  "message": "Access granted for Rahul Sharma",
  "holder": "Rahul Sharma"
}
```

Your RFID reader/controller can send the UID to this endpoint over the network.

### Important

The current project contains a software/demo RFID scan flow. The exact hardware integration depends on the RFID reader/controller you provide later. For USB serial readers, ESP32, Arduino, Raspberry Pi, or another controller, the integration layer can be added without changing the main dashboard.

## GitHub

Initialize the repository:

```bash
git init
git add .
git commit -m "Initial RFID access control system"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

Do not commit `.env` or the generated SQLite database.

## Production notes

Before exposing this outside your local network:

- Change `SECRET_KEY`.
- Add authentication/login.
- Put the application behind HTTPS.
- Restrict the RFID API to trusted devices/network ranges.
- Add database backups.
- Add hardware-specific authentication between the RFID controller and server.
