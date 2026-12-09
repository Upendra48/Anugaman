# Anugaman

Anugaman is a job application tracker built around a Kanban workflow. This
repository contains the Django REST Framework backend, which stores user,
board, column, and job data in MongoDB.

## Backend implementation

### Kanban data model

The backend uses MongoDB collections directly through PyMongo:

- `users` stores account details and password hashes.
- `boards` stores each user's boards.
- `columns` stores the ordered stages on a board.
- `jobs` stores applications and their current board, column, status, and order.

When a user registers, the backend creates a default **Job Hunt** board with
these columns: **Wishlist**, **Applied**, **Interviewing**, **Offer**, and
**Rejected**. A job belongs to a column and board; its status is derived from
the column's name. Moving a card updates its column, status, and order.

Protected board and job operations use the authenticated user's ID to scope
MongoDB queries. Board and column ownership is checked before a job can be
created or moved.

### Resume tracking

I added resume tracking because I kept forgetting which resume version I used
for a particular role. Each application can have its own optional PDF, so
opening that job card's details lets me review the exact resume associated
with the application.

#### Storage and preview flow

The create-job endpoint accepts the optional file as `multipart/form-data`.
The backend checks that it has a `.pdf` filename, contains a PDF signature, and
is no larger than 5 MiB. It then reads the upload as bytes and stores them in
the job document's `resume_pdf` field in MongoDB. PyMongo encodes those Python
bytes as BSON binary data. The file is embedded in the job document; it is not
stored in GridFS, a local media directory, or a separate file service.

When editing an application, a new optional `resume` PDF replaces the
currently attached file. Omitting the file keeps the existing resume; send
`remove_resume=true` with a multipart update to delete it. Replacement uploads
use the same PDF signature and 5 MiB validation as creation.

Job list and detail responses return only the `has_resume` flag, not the PDF
bytes. The binary field is excluded from normal job queries so listing jobs
doesn't load the file contents. To view a resume, the browser requests
`GET /api/jobs/{job_id}/resume/` with the user's bearer access token. The API
checks both the job ID and authenticated user ID, then responds with the PDF
as `application/pdf` and private, no-store caching headers.

The frontend reads that response as a JavaScript `Blob`, creates a temporary
object URL, and loads it into the details dialog's PDF `iframe`. The browser's
built-in PDF viewer renders the document; the project does not add a
third-party PDF viewing library. The temporary object URL is revoked when the
details dialog closes.

### Authentication and analytics

Registration and login use the `users` collection. Login returns access and
refresh JWTs; protected API requests send the access token as a bearer token:

```http
Authorization: Bearer <access-token>
```

The analytics endpoints query MongoDB directly for job totals, status counts,
and the five most recent applications.

## API reference

All API routes use the unversioned `/api/...` prefix. Board, job, and analytics
routes require a bearer access token.

### Authentication

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/register/` | Register a user and create their default board |
| `POST` | `/api/login/` | Log in and receive JWTs |
| `POST` | `/api/token/refresh/` | Exchange a refresh token for a new access token |
| `GET` | `/api/me/` | Get the current authenticated user |

Protected endpoints accept **access tokens only**. Send a refresh token to
`/api/token/refresh/` in a JSON body:

```json
{
  "refresh_token": "<refresh-token>"
}
```

The response contains a new `access_token`; refresh tokens cannot be used to
call board, job, or analytics endpoints directly.

### Boards

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/boards/` | List the current user's boards |
| `GET` | `/api/boards/{board_id}/` | Get a board |
| `GET` | `/api/boards/{board_id}/columns/` | List a board's columns in order |

### Jobs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/jobs/` | List jobs with pagination and optional filters |
| `POST` | `/api/jobs/` | Create a job, optionally with a resume PDF |
| `GET` | `/api/jobs/{job_id}/` | Get a job |
| `PUT`, `PATCH` | `/api/jobs/{job_id}/` | Update a job |
| `DELETE` | `/api/jobs/{job_id}/` | Delete a job |
| `PATCH` | `/api/jobs/{job_id}/move/` | Move a job to another column and order |
| `GET` | `/api/jobs/{job_id}/resume/` | View the job's attached resume PDF |

The job list accepts `page`, `limit`, `search` (matches title or company), and
`status` query parameters. To create a job, provide `title`, `company`, and
`column_id`; `location`, `salary`, and `description` are optional. The create
endpoint accepts `multipart/form-data` when attaching the optional `resume`
file. `PUT` and `PATCH` updates may also use `multipart/form-data` to replace
the optional `resume`; include `remove_resume=true` to delete an existing
resume, or omit both fields to leave it unchanged. Resume uploads must have a
`.pdf` filename and PDF signature and must not exceed 5 MiB. The returned job
includes `has_resume`; retrieve the file through the authenticated resume
endpoint. Job details in the UI show the attached PDF in a preview.

Move a job with a JSON body such as:

```json
{
  "target_column_id": "<column-id>",
  "new_order": 200
}
```

#### Move operation

The move service keeps the job document in MongoDB and updates its Kanban
fields:

1. It looks up the job by its ObjectId and the authenticated user's ID.
2. It verifies that the target column exists and belongs to a board owned by
   that user. If either check fails, the service stops without updating the job.
3. It sets `column_id` to the target column, `status` to the target column name
   in lowercase, and `order` to the submitted `new_order`.
4. It reloads the job and returns the formatted job data.

### Analytics

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/analytics/summary/` | Total jobs and counts for interviewing, offers, and rejections |
| `GET` | `/api/analytics/status-distribution/` | Job counts grouped by status |
| `GET` | `/api/analytics/recent-applications/` | The five most recent jobs |

Swagger UI is available at `/api/docs/swagger/`; ReDoc is at
`/api/docs/redoc/`.

## Redis status

**Redis is temporarily removed.** The backend currently reads and writes
application data and analytics directly to MongoDB; no Redis service or
`REDIS_HOST` setting is required. Login rate-limit counters use Django's
in-process cache at 10 requests per minute per IP and are not shared across
multiple application processes.

## Run locally

Requirements: Docker and a MongoDB database. The Compose file starts the
backend and a local MongoDB service. To use MongoDB Atlas instead, set
`MONGODB_URI` to the Atlas driver URI.

Create `backend/.env` with the following variables. Keep real credentials out
of source control and URL-encode special characters in MongoDB credentials.
Generate separate strong random values for `SECRET_KEY` and `JWT_SECRET_KEY`;
both are required for startup.

```dotenv
MONGODB_URI=mongodb+srv://<database-user>:<encoded-password>@<cluster-host>/
MONGODB_DB=job_tracker
SECRET_KEY=replace-with-a-long-random-secret
JWT_SECRET_KEY=replace-with-a-separate-long-random-secret
```

For Atlas, use the `mongodb+srv://...` URI from Atlas **Connect → Drivers**. In
Atlas **Network Access**, allow the backend's outbound IP addresses. Avoid
leaving `0.0.0.0/0` enabled.

For Atlas, start the backend from the repository root:

```bash
docker compose --env-file backend/.env -f backend/docker-compose.yml up --build --remove-orphans
```

For local MongoDB instead, set `MONGO_INITDB_ROOT_USERNAME` and
`MONGO_INITDB_ROOT_PASSWORD` in `backend/.env`, set `MONGODB_URI` to
`mongodb://<encoded-user>:<encoded-password>@mongodb:27017/?authSource=admin`,
and enable the local profile:

```bash
docker compose --profile local --env-file backend/.env -f backend/docker-compose.yml up --build --remove-orphans
```

The local MongoDB service requires credentials and is not published to the
host. Compose has development-only local credentials; override both values and
update `MONGODB_URI` together before storing persistent or sensitive data.
Existing MongoDB volumes created without authentication need a careful
migration before switching to authenticated access; do not delete the volume
if it contains data you need.

The backend is available at `http://localhost:8000/`. The HTML interface is at
`/`, registration is at `/register/`, and the health check is at `/health/`.
Local Compose disables HTTPS redirection because Gunicorn serves plain HTTP;
production keeps the redirect enabled behind Render's HTTPS proxy.

## Project layout

```text
backend/
├── apps/
│   ├── analytics/       # MongoDB-backed dashboard summaries
│   ├── authentication/  # Registration, login, and JWT validation
│   ├── boards/          # Board and column queries
│   └── jobs/            # Job CRUD, filtering, and Kanban moves
├── core/
│   └── settings/        # Django settings and URL routing
├── services/
│   ├── mongo_service.py # MongoDB client and database selection
│   └── validators.py   # Request data validation
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```
