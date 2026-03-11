# Guia de Aprendizaje: Docker + Kubernetes + GCP
# Desde cero, paso a paso, para que lo hagas sola

---

## PARTE 1: DOCKER - Containerizar tu app

### Que es Docker y por que lo necesitas?

Imagina que tu app funciona perfecto en tu computadora, pero cuando
la pasas a otra maquina falla porque tiene otra version de Python,
le faltan librerias, o la base de datos esta configurada diferente.

Docker resuelve esto: mete tu app dentro de un "contenedor" que
incluye TODO lo que necesita para funcionar. Es como una caja
que lleva tu codigo + Python + librerias + configuracion.

Asi, donde sea que muevas esa caja, funciona igual.

### Paso 1: Instalar Docker

1. Ve a https://www.docker.com/products/docker-desktop/
2. Descarga Docker Desktop para Windows
3. Instalalo y reinicia tu computadora
4. Abre una terminal y verifica:

```bash
docker --version
# Debe mostrar algo como: Docker version 24.x.x
```

### Paso 2: Entender el Dockerfile

Un Dockerfile es como una receta de cocina. Le dice a Docker
paso a paso como construir tu contenedor.

Crea el archivo `backend/Dockerfile` y vamos linea por linea:

```dockerfile
# LINEA 1: "Empieza con una computadora que ya tiene Python 3.11"
# Es como decir: dame una computadora limpia con Python instalado
# "slim" = version ligera (solo lo esencial, sin extras)
FROM python:3.11-slim

# LINEA 2: "Crea una carpeta /app y trabaja desde ahi"
# Es como hacer: mkdir /app && cd /app
WORKDIR /app

# LINEA 3: "Copia el archivo de dependencias"
# Copiamos PRIMERO solo requirements.txt (no todo el codigo)
# Por que? Por CACHE: si no cambias las dependencias,
# Docker no las reinstala cada vez que cambias tu codigo
COPY requirements.txt .

# LINEA 4: "Instala las dependencias"
# --no-cache-dir = no guardar cache de pip (imagen mas ligera)
RUN pip install --no-cache-dir -r requirements.txt

# LINEA 5: "Ahora si, copia todo el codigo"
COPY . .

# LINEA 6: "Este contenedor escucha en el puerto 5000"
# Es como decir: esta app usa el puerto 5000
# EXPOSE no abre el puerto, solo documenta cual usa
EXPOSE 5000

# LINEA 7: "Cuando arranque el contenedor, ejecuta esto"
# gunicorn = servidor de produccion (app.run() es solo para desarrollo)
# --bind 0.0.0.0:5000 = escucha en todas las interfaces de red
# --workers 4 = 4 procesos para manejar mas peticiones
# wsgi:app = archivo wsgi.py, variable app
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "wsgi:app"]
```

EJERCICIO: Escribe este Dockerfile tu misma sin copiar.
           Intenta recordar que hace cada linea.

### Paso 3: Entender .dockerignore

Igual que .gitignore le dice a Git que ignorar,
.dockerignore le dice a Docker que NO copiar al contenedor.

Crea `backend/.dockerignore`:

```
venv/           # no necesitamos el virtualenv, Docker instala fresh
__pycache__/    # archivos compilados de Python
.pytest_cache/  # cache de tests
instance/       # la base de datos SQLite local
tests/          # no necesitamos tests en produccion
.env            # NUNCA metas secrets en la imagen
*.pyc           # archivos compilados
```

### Paso 4: Construir tu primera imagen

```bash
cd backend

# docker build = construir imagen
# -t = tag (nombre de la imagen)
# . = busca el Dockerfile en el directorio actual
docker build -t mi-backend .
```

Vas a ver como Docker ejecuta cada paso del Dockerfile.
Fijate que cada linea crea una "capa" (layer).

```bash
# Ver tus imagenes
docker images
# Deberias ver "mi-backend" en la lista
```

### Paso 5: Ejecutar tu contenedor

```bash
# docker run = crear y ejecutar un contenedor
# -d = detached (en background, no bloquea tu terminal)
# -p 5000:5000 = mapear puerto: TU_PC:CONTENEDOR
# --name backend = darle nombre al contenedor
docker run -d -p 5000:5000 --name backend mi-backend
```

Ahora abre http://localhost:5000/health en tu navegador.
Deberia responder (aunque con error de DB porque no hay PostgreSQL).

```bash
# Ver contenedores corriendo
docker ps

# Ver logs del contenedor
docker logs backend

# Parar el contenedor
docker stop backend

# Eliminar el contenedor
docker rm backend
```

EJERCICIO: Para y elimina el contenedor.
           Vuelve a construir la imagen y ejecutala.
           Practica los comandos hasta que te sean naturales.

### Paso 6: Dockerfile del Frontend (Multi-stage build)

El frontend necesita 2 pasos:
1. Compilar React (npm run build) -> genera archivos estaticos
2. Servir esos archivos con Nginx (servidor web super rapido)

Crea `frontend/Dockerfile`:

```dockerfile
# ===== STAGE 1: BUILD =====
# Usamos node para compilar React
FROM node:20-alpine AS builder
WORKDIR /app

# Copiamos package.json PRIMERO (cache de dependencias)
COPY package.json package-lock.json ./

# npm ci = install pero mas estricto (usa package-lock.json exacto)
# Es mejor que npm install para produccion
RUN npm ci

# Ahora copiamos el codigo y compilamos
COPY . .
RUN npm run build
# Esto genera la carpeta dist/ con HTML, CSS, JS optimizado

# ===== STAGE 2: SERVE =====
# Imagen nueva y limpia, solo con Nginx
# (node y node_modules NO se incluyen, imagen mucho mas ligera)
FROM nginx:alpine

# Copiamos SOLO los archivos compilados del stage anterior
COPY --from=builder /app/dist /usr/share/nginx/html

# Copiamos nuestra configuracion de Nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

POR QUE MULTI-STAGE?
- Stage 1 con node: ~900MB (node_modules es enorme)
- Stage 2 con nginx: ~25MB (solo los archivos compilados)
- Tu imagen final pesa 25MB en vez de 900MB

### Paso 7: Entender nginx.conf

Nginx hace 2 cosas:
1. Sirve los archivos de React (HTML, CSS, JS)
2. Redirige las llamadas /api/ al backend

Crea `frontend/nginx.conf`:

```nginx
server {
    listen 80;         # Escuchar en puerto 80
    server_name _;     # Aceptar cualquier dominio

    root /usr/share/nginx/html;  # Donde estan los archivos de React
    index index.html;

    # Cuando el frontend llama a /api/tasks,
    # Nginx lo redirige a http://backend:5000/tasks
    # "backend" es el nombre del servicio en docker-compose
    location /api/ {
        proxy_pass http://backend:5000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Para React Router: si la URL no es un archivo real,
    # sirve index.html (React maneja las rutas en el cliente)
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

### Paso 8: Docker Compose - Orquestar multiples contenedores

Tu app tiene 3 partes: Frontend + Backend + Base de datos.
Docker Compose los levanta todos juntos y los conecta.

Crea `docker-compose.yml` en la RAIZ del proyecto:

```yaml
version: "3.8"

services:
  # ---- BASE DE DATOS ----
  db:
    image: postgres:16-alpine    # Imagen oficial de PostgreSQL
    environment:                  # Variables de entorno para configurar
      POSTGRES_DB: microtasks          # Nombre de la base de datos
      POSTGRES_USER: microtasks_user   # Usuario
      POSTGRES_PASSWORD: microtasks_pass  # Password
    volumes:
      - pgdata:/var/lib/postgresql/data  # Persistir datos (no se pierden al reiniciar)
    ports:
      - "5432:5432"             # Exponer para poder conectar con herramientas externas
    healthcheck:                 # Docker verifica que PostgreSQL esta listo
      test: ["CMD-SHELL", "pg_isready -U microtasks_user -d microtasks"]
      interval: 5s
      timeout: 3s
      retries: 5

  # ---- BACKEND ----
  backend:
    build: ./backend              # Construir desde backend/Dockerfile
    environment:                  # Estas variables las lee config.py
      DATABASE_URL: postgresql://microtasks_user:microtasks_pass@db:5432/microtasks
      #                                                         ^^
      #                            "db" es el nombre del servicio de arriba
      #                            Docker Compose crea una red interna donde
      #                            los servicios se encuentran por nombre
      JWT_SECRET_KEY: docker-dev-secret-change-in-prod
      CORS_ORIGINS: "http://localhost"
    ports:
      - "5000:5000"
    depends_on:
      db:
        condition: service_healthy  # No arrancar hasta que PostgreSQL este listo

  # ---- FRONTEND ----
  frontend:
    build: ./frontend
    ports:
      - "80:80"                   # Puerto 80 = http://localhost sin puerto
    depends_on:
      - backend                   # Esperar a que el backend arranque

# Volumen para que los datos de PostgreSQL persistan
volumes:
  pgdata:
```

### Paso 9: Levantar todo con Docker Compose

```bash
# Construir y levantar todo
docker-compose up --build

# La primera vez tarda porque descarga imagenes y compila.
# Las siguientes veces es rapido por el cache.
```

Abre http://localhost y deberia funcionar la app completa.

```bash
# Levantar en background
docker-compose up -d --build

# Ver logs de todos los servicios
docker-compose logs -f

# Ver logs solo del backend
docker-compose logs -f backend

# Parar todo
docker-compose down

# Parar y BORRAR los datos de la base de datos
docker-compose down -v
```

EJERCICIO IMPORTANTE:
1. Levanta todo con docker-compose up --build
2. Registra un usuario y crea algunas tareas
3. Para todo con docker-compose down
4. Vuelve a levantar con docker-compose up
5. Verifica que tus datos siguen ahi (gracias al volumen pgdata)
6. Ahora para con docker-compose down -v
7. Levanta de nuevo y verifica que los datos se perdieron

---

## PARTE 2: KUBERNETES (K8s)

### Que es Kubernetes y por que lo necesitas?

Docker Compose esta genial para desarrollo, pero en produccion
necesitas mas:

- Que pasa si tu backend se cae? -> K8s lo reinicia automaticamente
- Que pasa si tienes mucho trafico? -> K8s escala a mas instancias
- Que pasa si quieres actualizar sin downtime? -> K8s hace rolling updates

Kubernetes es un orquestador: gestiona tus contenedores en produccion.

### Conceptos clave (memorizalos para entrevistas)

```
POD         = La unidad minima. Contiene 1 o mas contenedores.
              Es como un mini-servidor con tu app dentro.

DEPLOYMENT  = Le dice a K8s: "quiero 2 copias de mi backend corriendo".
              Si una se cae, K8s crea otra automaticamente.

SERVICE     = Una direccion interna estable para encontrar tus pods.
              Los pods van y vienen, pero el Service siempre esta ahi.

CONFIGMAP   = Configuracion no sensible (variables de entorno).

SECRET      = Configuracion sensible (passwords, tokens).

INGRESS     = La puerta de entrada desde Internet hacia tu cluster.

NAMESPACE   = Una carpeta logica para organizar recursos.
              Como tener backend/ y frontend/ en tu codigo.
```

### Paso 10: Instalar kubectl y Minikube (para practicar local)

Antes de ir a GCP, practica en tu maquina con Minikube:

```bash
# Instalar kubectl (cliente de Kubernetes)
# En Windows con chocolatey:
choco install kubernetes-cli

# O descarga de: https://kubernetes.io/docs/tasks/tools/

# Instalar Minikube (cluster K8s local)
choco install minikube

# O descarga de: https://minikube.sigs.k8s.io/docs/start/

# Iniciar Minikube
minikube start

# Verificar
kubectl cluster-info
```

### Paso 11: Namespace - Tu espacio de trabajo

Crea `k8s/namespace.yaml`:

```yaml
apiVersion: v1           # Version del API de Kubernetes
kind: Namespace          # Tipo de recurso
metadata:
  name: micro-task-app   # Nombre del namespace
```

```bash
# Aplicar el manifiesto
kubectl apply -f k8s/namespace.yaml

# Verificar
kubectl get namespaces
# Deberias ver "micro-task-app" en la lista
```

CONCEPTO: `kubectl apply -f archivo.yaml` es como decirle a K8s:
"quiero que el estado del cluster sea lo que dice este archivo".
Si no existe, lo crea. Si ya existe, lo actualiza.

### Paso 12: ConfigMap y Secret

ConfigMap = configuracion publica
Secret = configuracion sensible (K8s la guarda encriptada)

Crea `k8s/configmap.yaml`:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: micro-task-app     # Va dentro de nuestro namespace
data:
  CORS_ORIGINS: "https://tu-dominio.com"
  JWT_EXPIRY_HOURS: "24"
```

Crea `k8s/secret.yaml`:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
  namespace: micro-task-app
type: Opaque
stringData:                        # stringData = texto plano (K8s lo codifica)
  JWT_SECRET_KEY: "tu-clave-super-secreta"
  DATABASE_URL: "postgresql://user:pass@127.0.0.1:5432/microtasks"
```

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml

# Verificar
kubectl get configmap -n micro-task-app
kubectl get secret -n micro-task-app
```

IMPORTANTE PARA ENTREVISTAS:
- Nunca metas secrets en el codigo o en Git
- En produccion real usarias herramientas como Sealed Secrets
  o External Secrets Operator
- stringData es para humanos, data es base64 encoded

### Paso 13: Deployment del Backend

Este es el archivo mas importante. Crea `k8s/backend-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: micro-task-app
spec:
  replicas: 2                    # QUIERO 2 COPIAS corriendo siempre
  selector:
    matchLabels:
      app: backend               # Este deployment gestiona pods con label "app: backend"
  template:                      # Plantilla para crear cada pod
    metadata:
      labels:
        app: backend             # Cada pod tendra esta etiqueta
    spec:
      containers:
        - name: backend
          image: tu-imagen-de-docker  # La imagen que subiste al registry
          ports:
            - containerPort: 5000

          # Inyectar variables de entorno desde ConfigMap y Secret
          envFrom:
            - configMapRef:
                name: app-config
            - secretRef:
                name: app-secrets

          # READINESS PROBE: "esta listo para recibir trafico?"
          # K8s no le envia trafico hasta que responda OK
          readinessProbe:
            httpGet:
              path: /health      # Tu endpoint de health check
              port: 5000
            initialDelaySeconds: 5    # Esperar 5s antes del primer check
            periodSeconds: 10         # Verificar cada 10s

          # LIVENESS PROBE: "sigue vivo?"
          # Si falla, K8s mata el pod y crea uno nuevo
          livenessProbe:
            httpGet:
              path: /health
              port: 5000
            initialDelaySeconds: 15
            periodSeconds: 20

          # RECURSOS: cuanto CPU y memoria puede usar
          resources:
            requests:              # Minimo garantizado
              cpu: 100m            # 100 milicores = 0.1 CPU
              memory: 128Mi        # 128 megabytes
            limits:                # Maximo permitido
              cpu: 500m
              memory: 256Mi
```

CONCEPTOS CLAVE PARA ENTREVISTAS:
- replicas: 2 = alta disponibilidad. Si un pod se cae, el otro sigue
- readinessProbe = no enviar trafico a pods que no estan listos
- livenessProbe = reiniciar pods que se colgaron
- resources = evitar que un pod consuma todo el servidor

### Paso 14: Service del Backend

El Service es como un "numero de telefono fijo" para tus pods.
Los pods cambian de IP constantemente, pero el Service siempre
tiene la misma direccion.

Crea `k8s/backend-service.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: backend                  # Otros pods lo encuentran como "backend"
  namespace: micro-task-app
spec:
  selector:
    app: backend                 # Redirige trafico a pods con label "app: backend"
  ports:
    - port: 5000                 # Puerto del Service
      targetPort: 5000           # Puerto del contenedor
  type: ClusterIP                # Solo accesible DENTRO del cluster
```

TIPOS DE SERVICE:
- ClusterIP = solo interno (lo que necesitas para el backend)
- NodePort = accesible desde fuera en un puerto alto (30000+)
- LoadBalancer = crea un balanceador de carga externo

### Paso 15: Deployment y Service del Frontend

Es igual que el backend pero mas simple:

Crea `k8s/frontend-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: micro-task-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
        - name: frontend
          image: tu-imagen-frontend
          ports:
            - containerPort: 80
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 200m
              memory: 128Mi
```

Crea `k8s/frontend-service.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: frontend
  namespace: micro-task-app
spec:
  selector:
    app: frontend
  ports:
    - port: 80
      targetPort: 80
  type: ClusterIP
```

### Paso 16: Ingress - La puerta de entrada

El Ingress conecta Internet con tus Services internos.

Crea `k8s/ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  namespace: micro-task-app
  annotations:
    kubernetes.io/ingress.class: "gce"   # Usar el ingress de Google Cloud
spec:
  defaultBackend:
    service:
      name: frontend        # Todo el trafico va al frontend
      port:
        number: 80
```

El flujo es: Internet -> Ingress -> Frontend (Nginx) -> /api/ -> Backend

### Paso 17: Comandos kubectl esenciales

```bash
# === VER RECURSOS ===
kubectl get pods -n micro-task-app          # Ver pods
kubectl get svc -n micro-task-app           # Ver services
kubectl get deploy -n micro-task-app        # Ver deployments
kubectl get all -n micro-task-app           # Ver TODO

# === DEBUGGEAR ===
kubectl logs -f deploy/backend -n micro-task-app    # Ver logs en tiempo real
kubectl describe pod NOMBRE-POD -n micro-task-app   # Detalle de un pod
kubectl exec -it NOMBRE-POD -n micro-task-app -- bash  # Entrar al pod

# === ESCALAR ===
kubectl scale deploy/backend --replicas=5 -n micro-task-app  # 5 copias

# === ACTUALIZAR ===
kubectl set image deploy/backend backend=nueva-imagen:v2 -n micro-task-app

# === BORRAR ===
kubectl delete -f k8s/                    # Borrar todo lo de la carpeta k8s
kubectl delete namespace micro-task-app   # Borrar el namespace y todo dentro
```

EJERCICIO: Practica con Minikube
1. Aplica todos los manifiestos
2. Verifica que los pods estan corriendo
3. Borra un pod manualmente (kubectl delete pod NOMBRE)
4. Observa como K8s crea uno nuevo automaticamente
5. Escala a 5 replicas y luego baja a 1

---

## PARTE 3: GOOGLE CLOUD PLATFORM (GCP)

### Que necesitas en GCP?

```
Artifact Registry  = Donde guardas tus imagenes Docker (como Docker Hub pero privado)
Cloud SQL          = Base de datos PostgreSQL gestionada por Google
GKE                = Google Kubernetes Engine (tu cluster de K8s en la nube)
```

### Paso 18: Crear cuenta y proyecto GCP

1. Ve a https://cloud.google.com/
2. Crea una cuenta (te dan $300 de credito gratis)
3. Crea un proyecto nuevo
4. Instala gcloud CLI: https://cloud.google.com/sdk/docs/install

```bash
# Inicializar gcloud
gcloud init
# Sigue las instrucciones para login y seleccionar proyecto

# Verificar
gcloud config list
```

### Paso 19: Habilitar APIs

GCP tiene muchos servicios. Necesitas activar los que vas a usar:

```bash
gcloud services enable \
  container.googleapis.com \        # GKE (Kubernetes)
  sqladmin.googleapis.com \         # Cloud SQL
  artifactregistry.googleapis.com \ # Registro de imagenes Docker
  iam.googleapis.com                # Gestion de permisos
```

### Paso 20: Crear Artifact Registry

Es donde guardas tus imagenes Docker. Como GitHub pero para imagenes.

```bash
# Crear el repositorio
gcloud artifacts repositories create micro-task-app \
  --repository-format=docker \
  --location=us-central1 \
  --description="Imagenes de micro-task-app"

# Configurar Docker para que pueda subir imagenes a GCP
gcloud auth configure-docker us-central1-docker.pkg.dev
```

### Paso 21: Subir imagenes a GCP

Las imagenes necesitan un nombre especial para GCP:

```
REGION-docker.pkg.dev/PROJECT_ID/REPO_NAME/IMAGE_NAME:TAG
```

Ejemplo real:

```bash
# Construir con el nombre de GCP
docker build -t us-central1-docker.pkg.dev/mi-proyecto/micro-task-app/backend:v1 ./backend
docker build -t us-central1-docker.pkg.dev/mi-proyecto/micro-task-app/frontend:v1 ./frontend

# Subir (push)
docker push us-central1-docker.pkg.dev/mi-proyecto/micro-task-app/backend:v1
docker push us-central1-docker.pkg.dev/mi-proyecto/micro-task-app/frontend:v1
```

Despues actualiza los `image:` en tus archivos de K8s con estos nombres.

### Paso 22: Crear Cloud SQL (PostgreSQL)

```bash
# Crear la instancia de PostgreSQL
gcloud sql instances create micro-task-db \
  --database-version=POSTGRES_16 \
  --tier=db-f1-micro \              # Tier mas barato (~$7/mes)
  --region=us-central1 \
  --root-password=TuPasswordSeguro

# Crear la base de datos dentro de la instancia
gcloud sql databases create microtasks --instance=micro-task-db

# Crear el usuario de la app
gcloud sql users create microtasks_user \
  --instance=micro-task-db \
  --password=OtroPasswordSeguro
```

POR QUE CLOUD SQL EN VEZ DE POSTGRESQL EN UN POD?
- Google se encarga de backups automaticos
- Google se encarga de actualizaciones de seguridad
- Google se encarga de alta disponibilidad
- Tu solo te preocupas por tu app

### Paso 23: Crear cluster GKE

```bash
# Crear cluster Autopilot
# Autopilot = Google gestiona los servidores, tu solo despliegas pods
gcloud container clusters create-auto micro-task-cluster \
  --region=us-central1

# Conectar kubectl a tu cluster de GCP
gcloud container clusters get-credentials micro-task-cluster \
  --region=us-central1

# Verificar
kubectl get nodes
# Deberia mostrar los nodos de tu cluster en GCP
```

AUTOPILOT vs STANDARD:
- Autopilot: Google gestiona todo, pagas por pod. Mas facil.
- Standard: Tu gestionas los nodos. Mas control, mas trabajo.
Para empezar y para entrevistas, Autopilot esta perfecto.

### Paso 24: Cloud SQL Auth Proxy

Tu backend en K8s necesita conectar con Cloud SQL.
No puedes conectar directamente (seguridad).
Usas el Cloud SQL Auth Proxy como "sidecar" (un contenedor extra
dentro del mismo pod que tu backend).

```
POD:
  [tu backend]  <-->  [cloud-sql-proxy]  <-->  [Cloud SQL]
                 localhost:5432          internet (encriptado)
```

Para que funcione, necesitas configurar permisos (IAM):

```bash
# 1. Crear una cuenta de servicio en GCP
gcloud iam service-accounts create cloud-sql-sa \
  --display-name="Cloud SQL Service Account"

# 2. Darle permiso para conectar a Cloud SQL
gcloud projects add-iam-policy-binding TU_PROJECT_ID \
  --member="serviceAccount:cloud-sql-sa@TU_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"

# 3. Vincular la cuenta de GCP con la de Kubernetes (Workload Identity)
gcloud iam service-accounts add-iam-policy-binding \
  cloud-sql-sa@TU_PROJECT_ID.iam.gserviceaccount.com \
  --role="roles/iam.workloadIdentityUser" \
  --member="serviceAccount:TU_PROJECT_ID.svc.id.goog[micro-task-app/cloud-sql-sa]"
```

WORKLOAD IDENTITY explicado simple:
- Tu pod de K8s tiene un ServiceAccount de Kubernetes
- Lo vinculas con un ServiceAccount de GCP
- Ahora tu pod puede usar servicios de GCP sin passwords en el codigo

### Paso 25: Desplegar

```bash
# 1. Reservar IP publica
gcloud compute addresses create micro-task-ip --global

# 2. Actualizar los archivos de K8s con tus datos reales
#    Reemplaza PROJECT_ID, REGION, INSTANCE_NAME, passwords

# 3. Aplicar todo
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/service-account.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/backend-service.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/frontend-service.yaml
kubectl apply -f k8s/ingress.yaml

# 4. Inicializar la base de datos
kubectl exec -it deploy/backend -n micro-task-app -- \
  python -c "from app import app; from database import db; \
  app.app_context().__enter__(); db.create_all()"

# 5. Ver que todo esta corriendo
kubectl get all -n micro-task-app

# 6. Obtener la IP publica (tarda unos minutos)
kubectl get ingress -n micro-task-app
```

---

## PARTE 4: PREGUNTAS DE ENTREVISTA

### Docker

P: Cual es la diferencia entre una imagen y un contenedor?
R: La imagen es la plantilla (como una clase en programacion).
   El contenedor es una instancia corriendo (como un objeto).
   De una imagen puedes crear multiples contenedores.

P: Que es un multi-stage build?
R: Usar multiples FROM en un Dockerfile. El primer stage compila
   la app (con herramientas pesadas). El segundo stage solo copia
   el resultado final (imagen ligera). Ejemplo: compilar React con
   Node (900MB) y servir con Nginx (25MB).

P: Que es Docker Compose?
R: Herramienta para definir y levantar multiples contenedores
   con un solo comando. Define servicios, redes y volumenes
   en un archivo YAML.

P: Como persistes datos en Docker?
R: Con volumes. Sin volumes, los datos se pierden al eliminar
   el contenedor.

### Kubernetes

P: Que es un Pod?
R: La unidad minima en K8s. Puede contener uno o mas contenedores
   que comparten red y almacenamiento. Generalmente 1 pod = 1 app.

P: Diferencia entre Deployment y Pod?
R: Un Pod es efimero (si se muere, no vuelve). Un Deployment
   gestiona pods: mantiene N replicas, reinicia pods caidos,
   hace rolling updates.

P: Que es un Service?
R: Una abstraccion que proporciona una IP estable y DNS para
   un grupo de pods. Los pods cambian de IP, el Service no.

P: Que son los probes (readiness/liveness)?
R: readinessProbe: verifica si el pod esta listo para recibir trafico.
   livenessProbe: verifica si el pod sigue funcionando. Si falla,
   K8s reinicia el pod.

P: Que es un Ingress?
R: El punto de entrada HTTP/HTTPS desde Internet al cluster.
   Enruta trafico a diferentes Services segun reglas (dominio, path).

P: Como manejas secrets en K8s?
R: Con el recurso Secret (base64 encoded). En produccion se usan
   herramientas como Sealed Secrets, External Secrets Operator,
   o HashiCorp Vault.

### GCP

P: Que es GKE Autopilot?
R: Kubernetes completamente gestionado por Google. No tienes que
   administrar nodos. Pagas por los recursos que usan tus pods.

P: Que es Cloud SQL Auth Proxy?
R: Un sidecar que crea un tunel encriptado entre tu pod y Cloud SQL.
   Maneja la autenticacion automaticamente usando Workload Identity.

P: Que es Workload Identity?
R: Un mecanismo de GKE que vincula ServiceAccounts de Kubernetes
   con ServiceAccounts de GCP. Permite que tus pods accedan a
   servicios de GCP sin guardar credenciales en el cluster.

---

## PARTE 5: EJERCICIOS PARA PRACTICAR

### Nivel 1: Docker
- [ ] Escribe el Dockerfile del backend de memoria
- [ ] Escribe el Dockerfile multi-stage del frontend de memoria
- [ ] Modifica el codigo del backend, reconstruye la imagen y verifica los cambios
- [ ] Levanta todo con docker-compose, crea datos, para, levanta de nuevo

### Nivel 2: Kubernetes
- [ ] Instala Minikube y despliega los manifiestos localmente
- [ ] Borra un pod y observa como K8s lo recrea
- [ ] Escala de 2 a 5 replicas y vuelve a 2
- [ ] Entra a un pod con kubectl exec y explora
- [ ] Mira los logs de un pod en tiempo real

### Nivel 3: GCP
- [ ] Crea una cuenta de GCP con el credito gratuito
- [ ] Sube una imagen a Artifact Registry
- [ ] Crea un cluster GKE Autopilot
- [ ] Despliega tu app completa
- [ ] Accede desde Internet con la IP del Ingress

### Nivel 4: Para la entrevista
- [ ] Explica la arquitectura completa en 2 minutos
- [ ] Dibuja el diagrama de como fluye una peticion HTTP
- [ ] Responde las preguntas de entrevista sin mirar
- [ ] Explica por que elegiste cada tecnologia
