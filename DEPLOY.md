# Guia de Despliegue - micro-task-app

## Arquitectura

```
Internet -> GKE Ingress -> Frontend (Nginx + React)
                               |
                               | /api/ proxy
                               v
                           Backend (Flask + Gunicorn)
                               |
                               | Cloud SQL Auth Proxy (sidecar)
                               v
                           Cloud SQL (PostgreSQL)
```

---

## 1. Desarrollo Local con Docker Compose

```bash
# Levantar todo (PostgreSQL + Backend + Frontend)
docker-compose up --build

# Acceder: http://localhost
# API directa: http://localhost:5000
```

---

## 2. Requisitos para GCP

- Cuenta de GCP con facturacion activa
- `gcloud` CLI instalado
- `kubectl` instalado
- Docker instalado

---

## 3. Configurar Proyecto GCP

```bash
# Establecer proyecto
gcloud config set project TU_PROJECT_ID

# Habilitar APIs necesarias
gcloud services enable \
  container.googleapis.com \
  sqladmin.googleapis.com \
  artifactregistry.googleapis.com \
  iam.googleapis.com
```

---

## 4. Crear Artifact Registry

```bash
# Crear repositorio de imagenes Docker
gcloud artifacts repositories create micro-task-app \
  --repository-format=docker \
  --location=us-central1

# Configurar Docker para autenticarse con GCP
gcloud auth configure-docker us-central1-docker.pkg.dev
```

---

## 5. Build y Push de Imagenes

```bash
# Backend
docker build -t us-central1-docker.pkg.dev/TU_PROJECT_ID/micro-task-app/backend:v1 ./backend
docker push us-central1-docker.pkg.dev/TU_PROJECT_ID/micro-task-app/backend:v1

# Frontend
docker build -t us-central1-docker.pkg.dev/TU_PROJECT_ID/micro-task-app/frontend:v1 ./frontend
docker push us-central1-docker.pkg.dev/TU_PROJECT_ID/micro-task-app/frontend:v1
```

---

## 6. Crear Cloud SQL (PostgreSQL)

```bash
# Crear instancia
gcloud sql instances create micro-task-db \
  --database-version=POSTGRES_16 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --root-password=TU_ROOT_PASSWORD

# Crear base de datos
gcloud sql databases create microtasks --instance=micro-task-db

# Crear usuario
gcloud sql users create microtasks_user \
  --instance=micro-task-db \
  --password=TU_USER_PASSWORD
```

---

## 7. Crear Cluster GKE

```bash
# Crear cluster Autopilot (GCP gestiona los nodos)
gcloud container clusters create-auto micro-task-cluster \
  --region=us-central1

# Obtener credenciales para kubectl
gcloud container clusters get-credentials micro-task-cluster \
  --region=us-central1
```

---

## 8. Configurar Workload Identity (IAM)

```bash
# Crear service account de GCP
gcloud iam service-accounts create cloud-sql-sa \
  --display-name="Cloud SQL Service Account"

# Dar permisos de Cloud SQL Client
gcloud projects add-iam-policy-binding TU_PROJECT_ID \
  --member="serviceAccount:cloud-sql-sa@TU_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"

# Vincular SA de GCP con SA de Kubernetes
gcloud iam service-accounts add-iam-policy-binding \
  cloud-sql-sa@TU_PROJECT_ID.iam.gserviceaccount.com \
  --role="roles/iam.workloadIdentityUser" \
  --member="serviceAccount:TU_PROJECT_ID.svc.id.goog[micro-task-app/cloud-sql-sa]"
```

---

## 9. Actualizar Manifiestos K8s

Antes de desplegar, reemplaza los placeholders en los archivos `k8s/`:

| Placeholder | Reemplazar con |
|-------------|---------------|
| `PROJECT_ID` | Tu ID de proyecto GCP |
| `REGION` | `us-central1` (o tu region) |
| `INSTANCE_NAME` | `micro-task-db` |
| `TU_PASSWORD` | Password del usuario de Cloud SQL |
| `CAMBIA-ESTO-genera-un-secret-real` | Un secret JWT real (usa `openssl rand -hex 32`) |

---

## 10. Desplegar en GKE

```bash
# Reservar IP estatica
gcloud compute addresses create micro-task-ip --global

# Aplicar manifiestos en orden
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/service-account.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/backend-service.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/frontend-service.yaml
kubectl apply -f k8s/ingress.yaml

# Inicializar tablas de la DB (ejecutar una vez)
kubectl exec -it deploy/backend -n micro-task-app -- \
  python -c "from app import app; from database import db; app.app_context().__enter__(); db.create_all()"
```

---

## 11. Verificar Despliegue

```bash
# Ver pods
kubectl get pods -n micro-task-app

# Ver servicios
kubectl get svc -n micro-task-app

# Ver ingress (tarda unos minutos en asignar IP)
kubectl get ingress -n micro-task-app

# Ver logs del backend
kubectl logs -f deploy/backend -n micro-task-app -c backend

# Health check
curl http://TU_IP/api/health
```

---

## Comandos Utiles

```bash
# Escalar replicas
kubectl scale deploy/backend --replicas=3 -n micro-task-app

# Actualizar imagen (despues de push)
kubectl set image deploy/backend backend=REGION-docker.pkg.dev/PROJECT_ID/micro-task-app/backend:v2 -n micro-task-app

# Borrar todo
kubectl delete namespace micro-task-app
```
