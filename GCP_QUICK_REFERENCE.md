# GCP Deployment - Quick Reference

## 🚀 Fastest Path (30 minutes)

### Step 1: Authenticate with GCP
```powershell
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

### Step 2: Build Docker Images
```powershell
# Set variables
$PROJECT_ID = gcloud config get-value project
$REGION = "us-central1"
$REGISTRY = "$REGION-docker.pkg.dev/$PROJECT_ID/medical-research"

# Configure Docker auth
gcloud auth configure-docker "$REGION-docker.pkg.dev"

# Build backend
docker build -t $REGISTRY/backend:latest backend/
docker push $REGISTRY/backend:latest

# Build frontend  
docker build -t $REGISTRY/frontend:latest frontend/
docker push $REGISTRY/frontend:latest
```

### Step 3: Enable APIs
```powershell
gcloud services enable run.googleapis.com pubsub.googleapis.com artifactregistry.googleapis.com
```

### Step 4: Deploy Backend
```powershell
gcloud run deploy medical-research-backend \
  --image=$REGISTRY/backend:latest \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID" \
  --memory=2Gi \
  --max-instances=10
```

### Step 5: Deploy Frontend
```powershell
$BACKEND_URL = gcloud run services describe medical-research-backend \
  --platform=managed --region=$REGION --format="value(status.url)"

gcloud run deploy medical-research-frontend \
  --image=$REGISTRY/frontend:latest \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --set-env-vars="VITE_API_BASE_URL=$BACKEND_URL" \
  --memory=512Mi
```

### Step 6: Test
```powershell
$FRONTEND_URL = gcloud run services describe medical-research-frontend \
  --platform=managed --region=$REGION --format="value(status.url)"

Write-Host "🌐 Visit: $FRONTEND_URL"
```

---

## 📋 Complete Setup (with Database)

### Prerequisites
- GCP Project created
- Billing enabled
- `gcloud` CLI installed

### 1️⃣ Create Project
```powershell
$PROJECT_ID = "medical-research-$(Get-Random -Minimum 1000 -Maximum 9999)"
gcloud projects create $PROJECT_ID
gcloud config set project $PROJECT_ID
```

### 2️⃣ Enable Services
```powershell
gcloud services enable \
  run.googleapis.com \
  pubsub.googleapis.com \
  artifactregistry.googleapis.com \
  sqladmin.googleapis.com \
  logging.googleapis.com
```

### 3️⃣ Create Artifact Registry
```powershell
$REGION = "us-central1"
gcloud artifacts repositories create medical-research \
  --repository-format=docker \
  --location=$REGION

$REGISTRY = "$REGION-docker.pkg.dev/$PROJECT_ID/medical-research"
gcloud auth configure-docker "$REGION-docker.pkg.dev"
```

### 4️⃣ Build & Push Images
```powershell
docker build -t $REGISTRY/backend:latest backend/ && docker push $REGISTRY/backend:latest
docker build -t $REGISTRY/frontend:latest frontend/ && docker push $REGISTRY/frontend:latest
```

### 5️⃣ Deploy Services
```powershell
# Backend
gcloud run deploy medical-research-backend \
  --image=$REGISTRY/backend:latest \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --memory=2Gi \
  --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID"

# Get backend URL
$BACKEND_URL = gcloud run services describe medical-research-backend \
  --platform=managed --region=$REGION --format="value(status.url)"

# Frontend
gcloud run deploy medical-research-frontend \
  --image=$REGISTRY/frontend:latest \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --memory=512Mi \
  --set-env-vars="VITE_API_BASE_URL=$BACKEND_URL"
```

### 6️⃣ Create Pub/Sub
```powershell
gcloud pubsub topics create llm-inference-requests
gcloud pubsub subscriptions create llm-inference-requests-sub \
  --topic=llm-inference-requests
```

---

## 🔧 Common Commands

### View Deployed Services
```powershell
gcloud run services list
```

### View Service Logs
```powershell
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=medical-research-backend" --limit 50
```

### Update Environment Variable
```powershell
gcloud run services update medical-research-backend \
  --set-env-vars=OLLAMA_MODEL=neural-chat \
  --region=$REGION
```

### Get Service URL
```powershell
gcloud run services describe medical-research-backend \
  --platform=managed \
  --region=$REGION \
  --format="value(status.url)"
```

### Scale Service
```powershell
gcloud run services update medical-research-backend \
  --min-instances=1 \
  --max-instances=10 \
  --region=$REGION
```

### Delete Service
```powershell
gcloud run services delete medical-research-backend --region=$REGION
```

---

## 💾 Database Setup (Optional)

### Create Cloud SQL (PostgreSQL)
```powershell
$DB_INSTANCE = "medical-research-db"

gcloud sql instances create $DB_INSTANCE \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=$REGION

# Get connection string
$DB_IP = gcloud sql instances describe $DB_INSTANCE --format="value(ipAddresses[0].ipAddress)"
Write-Host "Database IP: $DB_IP"

# Create database and user
gcloud sql databases create medical_research --instance=$DB_INSTANCE
gcloud sql users create medical-user --instance=$DB_INSTANCE --password="[SECURE_PASSWORD]"
```

### Connect from Cloud Run
```powershell
# Update backend environment variable
gcloud run services update medical-research-backend \
  --set-env-vars=MONGODB_URL="postgresql://medical-user:[PASSWORD]@$DB_IP/medical_research" \
  --region=$REGION
```

---

## 🧪 Testing

### Test Health Endpoint
```powershell
$BACKEND_URL = gcloud run services describe medical-research-backend \
  --platform=managed --region=$REGION --format="value(status.url)"

curl -s "$BACKEND_URL/health" | ConvertFrom-Json | Format-Table
```

### Test Chat Endpoint
```powershell
$payload = @{
    user_query = "What causes diabetes?"
    session_id = "test"
} | ConvertTo-Json

curl -s -X POST "$BACKEND_URL/api/chat" \
  -H "Content-Type: application/json" \
  -d $payload | ConvertFrom-Json
```

---

## 📊 Monitoring

### View Real-time Logs
```powershell
gcloud logging read --follow "resource.type=cloud_run_revision" --limit 20
```

### View Metrics
```powershell
gcloud monitoring time-series list \
  --filter="metric.type=run.googleapis.com/request_count"
```

### Create Budget Alert
```powershell
gcloud billing budgets create \
  --billing-account=[ACCOUNT_ID] \
  --display-name="Medical Research Budget" \
  --budget-amount=100 \
  --threshold-rule=spend=80%
```

---

## 🆘 Troubleshooting

### Service won't start?
```powershell
# Check logs
gcloud logging read "resource.type=cloud_run_revision AND severity=ERROR" --limit 20

# Check service details
gcloud run services describe medical-research-backend --platform=managed --region=$REGION
```

### Image not found?
```powershell
# List images in registry
gcloud artifacts docker images list $REGISTRY

# Rebuild and push
docker build -t $REGISTRY/backend:latest backend/
docker push $REGISTRY/backend:latest
```

### Database connection issues?
```powershell
# Get database IP
gcloud sql instances describe $DB_INSTANCE --format="value(ipAddresses[0].ipAddress)"

# Check Cloud SQL connection
gcloud sql connect $DB_INSTANCE --user=medical-user
```

---

## 💰 Cost Optimization

### Use minimal tier for dev/test
```powershell
gcloud run services update medical-research-backend \
  --min-instances=0 \
  --max-instances=5 \
  --region=$REGION
```

### Monitor spending
```powershell
gcloud billing accounts list
gcloud compute backend-services describe medical-research-backend --global
```

---

## 🎯 Next Steps After Deployment

1. **Configure Custom Domain**
   ```powershell
   gcloud run domain-mappings create --service=medical-research-frontend --domain=yourdomain.com
   ```

2. **Enable HTTPS**
   - Already enabled automatically on Cloud Run

3. **Set up CI/CD Pipeline**
   - See `GCP_DEPLOYMENT.md` Step 10

4. **Configure Alerts**
   ```powershell
   gcloud monitoring policies create --display-name="High Error Rate" --condition-threshold-value=5
   ```

5. **Schedule Backups**
   ```powershell
   gcloud sql backups create --instance=$DB_INSTANCE
   ```

---

## 📚 Additional Resources

- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Pub/Sub Guide](https://cloud.google.com/pubsub/docs)
- [Cloud SQL Setup](https://cloud.google.com/sql/docs)
- [Cloud Build CI/CD](https://cloud.google.com/build/docs)
- [GCP Pricing Calculator](https://cloud.google.com/products/calculator)
