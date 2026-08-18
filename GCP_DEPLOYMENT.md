# GCP Deployment Guide - Medical Research Assistant

This guide walks you through deploying the Medical Research Assistant to Google Cloud Platform (GCP).

**Deployment Architecture:**
```
┌─────────────────────────────────────────────────────────────┐
│                     GCP Platform                            │
│                                                             │
│  Cloud CDN + Cloud Storage  ──→  Frontend (React)          │
│                                        ↓                    │
│  Cloud Run (API Server)  ←────────────┘                    │
│       ↓                                                     │
│  Cloud Pub/Sub  ←──→  Cloud Run (Inference Worker)         │
│       ↓                                                     │
│  Cloud SQL (MongoDB)  ←──────────────┘                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

✅ **Before you start, ensure you have:**

1. **GCP Account** - Create at https://cloud.google.com
2. **Google Cloud SDK (gcloud)** - Install from https://cloud.google.com/sdk/docs/install
3. **Docker Desktop** - Already installed on your system
4. **jq** (optional) - For JSON parsing: `choco install jq`

Verify installations:
```powershell
gcloud --version
docker --version
```

---

## STEP 1: Create GCP Project & Enable APIs

### 1.1 Create a new GCP project

```powershell
# Set your project name
$PROJECT_NAME = "medical-research-assistant"
$PROJECT_ID = "medical-research-$(Get-Random -Minimum 10000 -Maximum 99999)"

# Create project
gcloud projects create $PROJECT_ID --name=$PROJECT_NAME

# Set as active project
gcloud config set project $PROJECT_ID

# Display project ID (you'll need this later)
Write-Host "📌 Project ID: $PROJECT_ID"
```

### 1.2 Enable required APIs

```powershell
# Enable services
gcloud services enable \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  sqladmin.googleapis.com \
  pubsub.googleapis.com \
  logging.googleapis.com \
  monitoring.googleapis.com \
  cloudresourcemanager.googleapis.com

# Verify APIs are enabled
gcloud services list --enabled | Select-String "artifactregistry|cloudbuild|run|sqladmin|pubsub"
```

### 1.3 Create service account

```powershell
# Create service account
gcloud iam service-accounts create medical-research-sa \
  --display-name="Medical Research Assistant Service Account"

# Get the service account email
$SA_EMAIL = gcloud iam service-accounts list \
  --filter="displayName:Medical Research Assistant Service Account" \
  --format="value(email)"

Write-Host "📌 Service Account: $SA_EMAIL"

# Grant necessary roles
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/pubsub.editor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/artifactregistry.reader"
```

---

## STEP 2: Create Artifact Registry

### 2.1 Create Docker repository

```powershell
# Create Artifact Registry repository
gcloud artifacts repositories create medical-research \
  --repository-format=docker \
  --location=us-central1 \
  --description="Docker images for Medical Research Assistant"

# Display repository URL
$REGISTRY_URL = "us-central1-docker.pkg.dev/$PROJECT_ID/medical-research"
Write-Host "📌 Docker Registry: $REGISTRY_URL"
```

### 2.2 Configure Docker authentication

```powershell
# Configure Docker to authenticate with Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev

# Test connection
docker pull us-central1-docker.pkg.dev/project-id/medical-research/test 2>&1 | Select-String "error" || Write-Host "✅ Docker auth configured"
```

---

## STEP 3: Build & Push Docker Images

### 3.1 Build backend Docker image

```powershell
cd backend

# Build image
$IMAGE_TAG = "us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:latest"

docker build -t $IMAGE_TAG `
  --build-arg OLLAMA_MODEL=neural-chat `
  .

# Push to Artifact Registry
docker push $IMAGE_TAG

Write-Host "✅ Backend image pushed: $IMAGE_TAG"

cd ..
```

### 3.2 Build frontend Docker image

```powershell
cd frontend

# Build image
$FRONTEND_TAG = "us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/frontend:latest"

docker build -t $FRONTEND_TAG .

# Push to Artifact Registry
docker push $FRONTEND_TAG

Write-Host "✅ Frontend image pushed: $FRONTEND_TAG"

cd ..
```

---

## STEP 4: Set Up Cloud SQL (MongoDB)

### 4.1 Create Cloud SQL instance

```powershell
# Create Cloud SQL PostgreSQL instance (MongoDB alternative)
# Note: For true MongoDB, use MongoDB Atlas with Cloud SQL Proxy

$INSTANCE_NAME = "medical-research-db"

gcloud sql instances create $INSTANCE_NAME \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --storage-auto-increase \
  --storage-auto-increase-limit=100 \
  --backup-start-time=03:00 \
  --enable-bin-log

Write-Host "✅ Cloud SQL instance created: $INSTANCE_NAME"
```

### 4.2 Create database and user

```powershell
# Create database
gcloud sql databases create medical_research \
  --instance=$INSTANCE_NAME

# Create database user
gcloud sql users create medical-user \
  --instance=$INSTANCE_NAME \
  --password="[GENERATE_SECURE_PASSWORD]"

Write-Host "📌 Database: medical_research"
Write-Host "📌 User: medical-user"
```

### 4.3 Get connection string

```powershell
# Get public IP address
$DB_IP = gcloud sql instances describe $INSTANCE_NAME --format="value(ipAddresses[0].ipAddress)"

$CONNECTION_STRING = "postgresql://medical-user:[PASSWORD]@$DB_IP/medical_research"
Write-Host "📌 Connection String: $CONNECTION_STRING"
```

---

## STEP 5: Configure Cloud Pub/Sub

### 5.1 Create topics and subscriptions

```powershell
# Create request topic
gcloud pubsub topics create llm-inference-requests

# Create subscription
gcloud pubsub subscriptions create llm-inference-requests-sub \
  --topic=llm-inference-requests \
  --ack-deadline=60

# Create results topic
gcloud pubsub topics create llm-inference-results

gcloud pubsub subscriptions create llm-inference-results-sub \
  --topic=llm-inference-results

Write-Host "✅ Pub/Sub topics and subscriptions created"
```

---

## STEP 6: Deploy Backend to Cloud Run

### 6.1 Create .env file for deployment

```powershell
# Create production .env file
@"
GCP_PROJECT_ID=$PROJECT_ID
MONGODB_URL=postgresql://medical-user:[PASSWORD]@$DB_IP/medical_research
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=neural-chat
PUBSUB_TOPIC_REQUESTS=llm-inference-requests
PUBSUB_SUBSCRIPTION_REQUESTS=llm-inference-requests-sub
LANGSMITH_ENABLED=false
"@ | Out-File backend/.env.prod

Write-Host "✅ Production .env file created"
```

### 6.2 Deploy backend service

```powershell
$BACKEND_IMAGE = "us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:latest"

gcloud run deploy medical-research-backend `
  --image=$BACKEND_IMAGE `
  --platform=managed `
  --region=us-central1 `
  --allow-unauthenticated `
  --set-env-vars=GCP_PROJECT_ID=$PROJECT_ID,PUBSUB_TOPIC_REQUESTS=llm-inference-requests,OLLAMA_MODEL=neural-chat `
  --service-account=$SA_EMAIL `
  --memory=2Gi `
  --timeout=300 `
  --max-instances=10

# Get service URL
$BACKEND_URL = gcloud run services describe medical-research-backend `
  --platform=managed `
  --region=us-central1 `
  --format="value(status.url)"

Write-Host "✅ Backend deployed: $BACKEND_URL"
```

---

## STEP 7: Deploy Frontend to Cloud Run

### 7.1 Deploy frontend service

```powershell
$FRONTEND_IMAGE = "us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/frontend:latest"

gcloud run deploy medical-research-frontend `
  --image=$FRONTEND_IMAGE `
  --platform=managed `
  --region=us-central1 `
  --allow-unauthenticated `
  --set-env-vars=VITE_API_BASE_URL=$BACKEND_URL `
  --memory=512Mi `
  --timeout=60 `
  --max-instances=5

# Get service URL
$FRONTEND_URL = gcloud run services describe medical-research-frontend `
  --platform=managed `
  --region=us-central1 `
  --format="value(status.url)"

Write-Host "✅ Frontend deployed: $FRONTEND_URL"
```

---

## STEP 8: Deploy Inference Worker

### 8.1 Create worker Cloud Run service

```powershell
# Deploy inference worker
gcloud run deploy medical-research-worker `
  --image=$BACKEND_IMAGE `
  --platform=managed `
  --region=us-central1 `
  --no-allow-unauthenticated `
  --set-env-vars=GCP_PROJECT_ID=$PROJECT_ID,PUBSUB_SUBSCRIPTION_REQUESTS=llm-inference-requests-sub,WORKER_MODE=true `
  --service-account=$SA_EMAIL `
  --memory=4Gi `
  --timeout=600 `
  --max-instances=3

Write-Host "✅ Inference worker deployed"
```

---

## STEP 9: Configure Monitoring & Logging

### 9.1 View logs

```powershell
# Backend logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=medical-research-backend" \
  --limit 50 \
  --format json

# Inference worker logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=medical-research-worker" \
  --limit 50 \
  --format json
```

### 9.2 Set up alerts

```powershell
# Create alert policy for error rate
gcloud alpha monitoring policies create \
  --notification-channels=[CHANNEL_ID] \
  --display-name="Medical Research - High Error Rate" \
  --condition-display-name="Error rate > 5%" \
  --condition-threshold-value=5 \
  --condition-threshold-duration=300s
```

---

## STEP 10: Set Up CI/CD Pipeline

### 10.1 Create Cloud Build configuration

Create a file named **cloudbuild.yaml** in your repo root:

```yaml
steps:
  # Build backend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:$SHORT_SHA', '-f', 'backend/Dockerfile', 'backend/']

  # Push backend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:$SHORT_SHA']

  # Build frontend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/frontend:$SHORT_SHA', '-f', 'frontend/Dockerfile', 'frontend/']

  # Push frontend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/frontend:$SHORT_SHA']

  # Deploy backend
  - name: 'gcr.io/cloud-builders/gke-deploy'
    args:
      - run
      - --filename=k8s/
      - --image=us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:$SHORT_SHA
      - --location=us-central1
      - --cluster=medical-research-cluster

images:
  - 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/backend:$SHORT_SHA'
  - 'us-central1-docker.pkg.dev/$PROJECT_ID/medical-research/frontend:$SHORT_SHA'

timeout: 1800s
```

### 10.2 Connect GitHub repository

```powershell
# Link GitHub repo to Cloud Build
gcloud builds connect --repository-name=medical-research-assistant `
  --repository-owner=[YOUR_GITHUB_USERNAME] `
  --region=us-central1

# Create trigger
gcloud builds triggers create github `
  --repo-name=medical-research-assistant `
  --repo-owner=[YOUR_GITHUB_USERNAME] `
  --branch-pattern="^main$" `
  --build-config=cloudbuild.yaml
```

---

## STEP 11: Test Deployment

### 11.1 Test backend API

```powershell
# Get backend URL
$BACKEND_URL = gcloud run services describe medical-research-backend `
  --platform=managed `
  --region=us-central1 `
  --format="value(status.url)"

# Test health endpoint
curl -s "$BACKEND_URL/health" | ConvertFrom-Json | Format-Table

# Test chat endpoint
$payload = @{
    user_query = "What is diabetes?"
    session_id = "test-session"
} | ConvertTo-Json

curl -s -X POST "$BACKEND_URL/api/chat" `
  -H "Content-Type: application/json" `
  -d $payload | ConvertFrom-Json | Format-Table
```

### 11.2 Visit frontend

```powershell
# Get frontend URL
$FRONTEND_URL = gcloud run services describe medical-research-frontend `
  --platform=managed `
  --region=us-central1 `
  --format="value(status.url)"

Write-Host "🌐 Frontend: $FRONTEND_URL"
Write-Host "🔗 Open in browser: $FRONTEND_URL"
```

---

## STEP 12: Troubleshooting

### Check service status

```powershell
# List all services
gcloud run services list

# Get service details
gcloud run services describe medical-research-backend --platform=managed --region=us-central1

# View recent deployments
gcloud run revisions list --service=medical-research-backend --region=us-central1
```

### View logs

```powershell
# Stream logs in real-time
gcloud logging read --follow "resource.type=cloud_run_revision AND resource.labels.service_name=medical-research-backend"

# Search for errors
gcloud logging read "resource.type=cloud_run_revision AND severity=ERROR" --limit 20
```

### Update environment variables

```powershell
gcloud run services update medical-research-backend \
  --update-env-vars=OLLAMA_MODEL=neural-chat \
  --region=us-central1
```

---

## STEP 13: Cost Optimization

### Use Cloud Run with Auto-scaling

```powershell
# Set auto-scaling configuration
gcloud run services update medical-research-backend \
  --min-instances=1 \
  --max-instances=5 \
  --region=us-central1
```

### Monitor costs

```powershell
# View current costs
gcloud billing accounts list

# Set budget alerts
gcloud billing budgets create \
  --billing-account=[BILLING_ACCOUNT_ID] \
  --display-name="Medical Research Assistant Budget" \
  --budget-amount=100 \
  --threshold-rule=spend=50% \
  --threshold-rule=spend=90%
```

---

## STEP 14: Production Checklist

Before going live:

- [ ] ✅ Database backed up and replicated
- [ ] ✅ Monitoring and alerting configured
- [ ] ✅ Security: Service accounts with minimal permissions
- [ ] ✅ SSL/TLS enabled (Cloud Run auto-provides)
- [ ] ✅ CORS configured for frontend
- [ ] ✅ API rate limiting enabled
- [ ] ✅ Secrets stored in Secret Manager (not env vars)
- [ ] ✅ Logging and error tracking (Cloud Logging)
- [ ] ✅ CI/CD pipeline tested
- [ ] ✅ Disaster recovery plan documented

---

## Summary

**Deployed Services:**

| Service | URL | Type |
|---------|-----|------|
| Backend API | Cloud Run | Managed |
| Frontend UI | Cloud Run | Static + CDN |
| Inference Worker | Cloud Run | Managed |
| Database | Cloud SQL | PostgreSQL |
| Message Queue | Cloud Pub/Sub | Managed |

**Next Steps:**
1. Monitor Cloud Run metrics
2. Set up budget alerts
3. Configure custom domain (if needed)
4. Implement backup strategy
5. Plan scaling for high load

For more details, see [GCP Documentation](https://cloud.google.com/docs)
