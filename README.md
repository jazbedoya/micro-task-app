# Micro Task App

Full stack task manager con autenticacion JWT, containerizado con Docker y desplegado en Google Kubernetes Engine (GKE) con Cloud SQL.

## Tech Stack

**Backend:** Python, Flask, SQLAlchemy, JWT, Gunicorn, PostgreSQL

**Frontend:** React, Vite, Axios, React Router

**DevOps:** Docker, Docker Compose, Kubernetes, GCP (GKE, Cloud SQL, Artifact Registry)

**Testing:** Pytest (21 tests)

## Arquitectura

```
Internet
   |
   v
GKE Ingress
   |
   v
Frontend (Nginx + React)
   |
   | /api/ proxy
   v
Backend (Flask + Gunicorn) x2 replicas
   |
   | Cloud SQL Auth Proxy (sidecar)
   v
Cloud SQL (PostgreSQL)
```

## Endpoints API

| Metodo | Ruta | Descripcion | Auth |
|--------|------|-------------|------|
| POST | `/auth/register` | Registro de usuario | No |
| POST | `/auth/login` | Login, devuelve JWT | No |
| GET | `/health` | Health check (K8s probes) | No |
| GET | `/tasks` | Listar tareas del usuario | JWT |
| POST | `/tasks` | Crear tarea | JWT |
| GET | `/tasks/:id` | Obtener tarea | JWT |
| PUT | `/tasks/:id` | Editar tarea | JWT |
| DELETE | `/tasks/:id` | Eliminar tarea | JWT |
| POST | `/tasks/:id/toggle` | Toggle completada | JWT |

## Quick Start

### Desarrollo local (sin Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
python app.py
# -> http://localhost:5000

# Frontend
cd frontend
npm install
npm run dev
# -> http://localhost:3000
```

### Con Docker Compose

```bash
docker-compose up --build
# -> http://localhost
```

Levanta 3 servicios: PostgreSQL + Backend + Frontend

## Tests

```bash
cd backend
pytest -v
```

```
21 passed
  9 auth tests (registro, login, validaciones)
 12 task tests (CRUD, permisos, aislamiento de usuarios)
```

## Estructura del Proyecto

```
micro-task-app/
├── backend/
│   ├── Dockerfile
│   ├── app.py                 # Flask app + task routes
│   ├── auth.py                # Auth blueprint (register/login)
│   ├── config.py              # Environment variables
│   ├── models.py              # User + Task models
│   ├── database.py            # SQLAlchemy init
│   ├── wsgi.py                # Gunicorn entry point
│   ├── requirements.txt
│   └── tests/
│       ├── conftest.py        # Fixtures (app, client, auth_headers)
│       ├── test_auth.py
│       └── test_tasks.py
├── frontend/
│   ├── Dockerfile             # Multi-stage: Node build -> Nginx serve
│   ├── nginx.conf             # SPA fallback + /api/ proxy
│   ├── vite.config.js
│   └── src/
│       ├── api/client.js      # Axios + JWT interceptor
│       ├── context/AuthContext.jsx
│       ├── pages/             # Login, Register, Tasks
│       └── components/        # TaskForm, TaskItem, ProtectedRoute
├── k8s/
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── service-account.yaml   # Workload Identity for Cloud SQL
│   ├── backend-deployment.yaml  # 2 replicas + Cloud SQL Proxy sidecar
│   ├── backend-service.yaml
│   ├── frontend-deployment.yaml
│   ├── frontend-service.yaml
│   └── ingress.yaml           # GCE Ingress
├── docker-compose.yml         # Local dev: PostgreSQL + Backend + Frontend
├── DEPLOY.md                  # Step-by-step GKE deployment guide
└── .gitignore
```

## Kubernetes Features

- **2 replicas** por servicio (alta disponibilidad)
- **Readiness/Liveness probes** con `/health` endpoint
- **Resource limits** en CPU y memoria
- **Cloud SQL Auth Proxy** como sidecar con Workload Identity
- **ConfigMap** para config publica, **Secret** para datos sensibles
- **GCE Ingress** con IP estatica global

## Deploy a GKE

Ver [DEPLOY.md](DEPLOY.md) para la guia completa paso a paso.

```bash
# Resumen rapido
gcloud container clusters create-auto micro-task-cluster --region=us-central1
gcloud container clusters get-credentials micro-task-cluster --region=us-central1
kubectl apply -f k8s/
```
