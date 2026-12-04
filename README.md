# Anugaman 

A job application tracking backend system built with **Django REST Framework**, **MongoDB**.

Anugaman helps users manage and track their job applications using a modern Kanban-style workflow.

---

# Features

- JWT Authentication
- User Registration & Login
- Protected API Routes
- Auto Board Initialization
- Kanban Board System
- Job Application Management
- Redis Caching
- REST API Backend
- Dockerized Backend
- CI/CD with GitHub Actions
- Scalable Project Architecture

---

# Tech Stack

## Backend
- Django
- Django REST Framework
- MongoDB
- Redis
- JWT Authentication
- Docker
- GitHub Actions


---

# Project Structure

```bash
Anugaman/
│
├── backend/
│   ├── apps/
│   ├── config/
│   ├── requirements.txt
│   └── manage.py
│
|
│
├── docker-compose.yml
│
└── README.md
```

---

# Backend Setup

## 1. Clone Repository

```bash
git clone https://github.com/Upendra48/Anugaman.git

cd Anugaman
```

---

## 2. Configure MongoDB Atlas

In Atlas, allow the IP address your backend will connect from under **Network Access** and create a database user under **Database Access**. Keep the database password private.

Copy `backend/.env.example` to `backend/.env` (or update the existing file), then replace `<db_password>` in `MONGODB_URI` with the database user's password. URL-encode special characters in the password. Set `MONGODB_DB` to the database name you want the application to use. The `.env` file is ignored by Git.

## 3. Start Docker Containers

```bash
docker compose --env-file backend/.env -f backend/docker-compose.yml up --build
```

---

## 4. Backend Runs At

```bash
http://localhost:8000/
```

Sign in at `/` to organize applications on a color-coded Kanban board. New users can select **Register here** to open `/register/`. Drag cards between stages, search and filter applications, manage application details, and open the expandable insights panel. Swagger documentation is available at `/api/docs/swagger/`.

---

# Authentication

Authentication uses JWT Tokens.

After login:
- Access Token is returned
- Use token in protected routes

Example:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

---

# API Endpoints

## Authentication APIs

### Register User

```http
POST /api/auth/register/
```

### Login User

```http
POST /api/auth/login/
```

### Get Current User

```http
GET /api/me/
```

Protected Route 

---

## Board APIs

### Get User Boards

```http
GET /api/v1/boards/
```

Protected Route 

---

### Get Board Columns

```http
GET /api/v1/boards/{board_id}/columns/
```

Protected Route 

### Get a Board

```http
GET /api/boards/{board_id}/
```

Protected Route

---

## Job APIs

### Create Job Application

```http
POST /api/v1/jobs/
```

Protected Route 

---

### Get Jobs (Paginated)

```http
GET /api/v1/jobs/
```

Protected Route 

---

### Update Job

```http
PATCH /api/v1/jobs/{job_id}/
```

Protected Route 

---

### Delete Job

```http
DELETE /api/v1/jobs/{job_id}/
```

Protected Route 

### Move Job

```http
PATCH /api/jobs/{job_id}/move/
```

Protected Route

## Analytics APIs

### Dashboard Summary

```http
GET /api/analytics/summary/
```

### Application Status Distribution

```http
GET /api/analytics/status-distribution/
```

### Recent Applications

```http
GET /api/analytics/recent-applications/
```

All analytics endpoints require authentication.

## API URLs

Only the current unversioned `/api/...` endpoints are supported. Swagger documentation is served at `/`; `/api/docs/swagger/` remains a documentation alias.

---

# Redis Cache

Redis is used for caching frequently accessed data to improve API performance.

## Cached Features
- Job Listings
- Board Data
- Faster API Responses

## Benefits
- Reduced database load
- Faster response time
- Better scalability

---

# API Testing

API testing is done using Postman.

---

# Docker

The backend is fully dockerized.

## Services
- Django Backend
- MongoDB
- Redis

Run:

```bash
docker compose --env-file backend/.env -f backend/docker-compose.yml up
```

---

# CI/CD

GitHub Actions automatically:

- Installs dependencies
- Runs backend checks
- Validates pull requests

---

# Branching Strategy

```bash
main
develop
feature/*
```

## Workflow

1. Create feature branch
2. Push changes
3. Open Pull Request
4. Merge into develop
5. Merge develop → main

---

# Future Improvements

- Analytics Dashboard
- Drag & Drop Kanban
- Notifications
- Resume Uploads
- AI Resume Analysis
- Job Search Integration

---

# Author

Upendra Raj Joshi

GitHub:
https://github.com/Upendra48
