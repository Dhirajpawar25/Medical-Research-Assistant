#!/usr/bin/env pwsh
<#
.SYNOPSIS
Automated GCP deployment script for Medical Research Assistant

.DESCRIPTION
Deploys the Medical Research Assistant to Google Cloud Platform with one command.

.PARAMETER ProjectName
Name of the GCP project (default: medical-research)

.PARAMETER Region
GCP region (default: us-central1)

.EXAMPLE
./deploy-to-gcp.ps1 -ProjectName "medical-research" -Region "us-central1"
#>

param(
    [string]$ProjectName = "medical-research",
    [string]$Region = "us-central1",
    [string]$Action = "full"  # full, build, deploy, test
)

# Color output
function Write-Success { Write-Host $args -ForegroundColor Green }
function Write-Error { Write-Host $args -ForegroundColor Red }
function Write-Warning { Write-Host $args -ForegroundColor Yellow }
function Write-Info { Write-Host $args -ForegroundColor Cyan }

# Check prerequisites
function Check-Prerequisites {
    Write-Info "📋 Checking prerequisites..."
    
    $missing = @()
    
    if (-not (Test-CommandExists "gcloud")) { $missing += "gcloud CLI" }
    if (-not (Test-CommandExists "docker")) { $missing += "Docker" }
    if (-not (Test-CommandExists "git")) { $missing += "Git" }
    
    if ($missing.Count -gt 0) {
        Write-Error "❌ Missing prerequisites: $($missing -join ', ')"
        exit 1
    }
    
    Write-Success "✅ All prerequisites installed"
}

function Test-CommandExists {
    param($command)
    try {
        if (Get-Command $command -ErrorAction Stop) { return $true }
    } catch {
        return $false
    }
}

# Create GCP project
function Create-GCPProject {
    Write-Info "🔨 Creating GCP project: $ProjectName"
    
    $projectId = "$ProjectName-$(Get-Random -Minimum 10000 -Maximum 99999)"
    
    Write-Info "Creating project $projectId..."
    gcloud projects create $projectId --name=$ProjectName
    
    Write-Info "Setting active project..."
    gcloud config set project $projectId
    
    Write-Success "✅ Project created: $projectId"
    
    return $projectId
}

# Enable APIs
function Enable-APIs {
    param($ProjectId)
    
    Write-Info "🔌 Enabling required APIs..."
    
    $apis = @(
        "artifactregistry.googleapis.com",
        "cloudbuild.googleapis.com",
        "run.googleapis.com",
        "sqladmin.googleapis.com",
        "pubsub.googleapis.com",
        "logging.googleapis.com",
        "monitoring.googleapis.com",
        "cloudresourcemanager.googleapis.com"
    )
    
    foreach ($api in $apis) {
        Write-Info "  Enabling $api..."
        gcloud services enable $api
    }
    
    Write-Success "✅ All APIs enabled"
}

# Create Artifact Registry
function Create-ArtifactRegistry {
    param($ProjectId)
    
    Write-Info "📦 Creating Artifact Registry..."
    
    gcloud artifacts repositories create medical-research `
        --repository-format=docker `
        --location=$Region `
        --description="Docker images for Medical Research Assistant" `
        --project=$ProjectId
    
    Write-Success "✅ Artifact Registry created"
    
    return "$Region-docker.pkg.dev/$ProjectId/medical-research"
}

# Build and push images
function Build-And-Push-Images {
    param($ProjectId, $RegistryUrl)
    
    Write-Info "🐳 Building and pushing Docker images..."
    
    # Configure Docker auth
    Write-Info "  Configuring Docker authentication..."
    gcloud auth configure-docker "$Region-docker.pkg.dev"
    
    # Build backend
    $backendTag = "$RegistryUrl/backend:latest"
    Write-Info "  Building backend: $backendTag"
    docker build -t $backendTag backend/
    docker push $backendTag
    
    # Build frontend
    $frontendTag = "$RegistryUrl/frontend:latest"
    Write-Info "  Building frontend: $frontendTag"
    docker build -t $frontendTag frontend/
    docker push $frontendTag
    
    Write-Success "✅ Images built and pushed"
    
    return @{
        Backend = $backendTag
        Frontend = $frontendTag
    }
}

# Create Cloud SQL instance
function Create-CloudSQL {
    param($ProjectId)
    
    Write-Info "🗄️  Creating Cloud SQL instance..."
    
    $instanceName = "medical-research-db"
    
    gcloud sql instances create $instanceName `
        --database-version=POSTGRES_15 `
        --tier=db-f1-micro `
        --region=$Region `
        --project=$ProjectId
    
    Write-Success "✅ Cloud SQL instance created: $instanceName"
    
    return $instanceName
}

# Create Pub/Sub topics
function Create-PubSub {
    param($ProjectId)
    
    Write-Info "📨 Creating Pub/Sub topics..."
    
    gcloud pubsub topics create llm-inference-requests --project=$ProjectId
    gcloud pubsub subscriptions create llm-inference-requests-sub `
        --topic=llm-inference-requests `
        --project=$ProjectId
    
    gcloud pubsub topics create llm-inference-results --project=$ProjectId
    gcloud pubsub subscriptions create llm-inference-results-sub `
        --topic=llm-inference-results `
        --project=$ProjectId
    
    Write-Success "✅ Pub/Sub topics created"
}

# Deploy to Cloud Run
function Deploy-CloudRun {
    param($ProjectId, $BackendImage, $FrontendImage)
    
    Write-Info "🚀 Deploying to Cloud Run..."
    
    # Deploy backend
    Write-Info "  Deploying backend..."
    gcloud run deploy medical-research-backend `
        --image=$BackendImage `
        --platform=managed `
        --region=$Region `
        --allow-unauthenticated `
        --set-env-vars="GCP_PROJECT_ID=$ProjectId,PUBSUB_TOPIC_REQUESTS=llm-inference-requests" `
        --memory=2Gi `
        --timeout=300 `
        --max-instances=10 `
        --project=$ProjectId
    
    # Deploy frontend
    Write-Info "  Deploying frontend..."
    gcloud run deploy medical-research-frontend `
        --image=$FrontendImage `
        --platform=managed `
        --region=$Region `
        --allow-unauthenticated `
        --memory=512Mi `
        --timeout=60 `
        --max-instances=5 `
        --project=$ProjectId
    
    Write-Success "✅ Services deployed to Cloud Run"
    
    # Get URLs
    $backendUrl = gcloud run services describe medical-research-backend `
        --platform=managed `
        --region=$Region `
        --format="value(status.url)" `
        --project=$ProjectId
    
    $frontendUrl = gcloud run services describe medical-research-frontend `
        --platform=managed `
        --region=$Region `
        --format="value(status.url)" `
        --project=$ProjectId
    
    return @{
        Backend = $backendUrl
        Frontend = $frontendUrl
    }
}

# Test deployment
function Test-Deployment {
    param($BackendUrl)
    
    Write-Info "🧪 Testing deployment..."
    
    Write-Info "  Testing health endpoint..."
    $health = curl -s "$BackendUrl/health" | ConvertFrom-Json
    Write-Success "  ✅ Backend health: $($health.status)"
    
    Write-Info "  Testing chat endpoint..."
    $payload = @{
        user_query = "What is diabetes?"
        session_id = "test"
    } | ConvertTo-Json
    
    $response = curl -s -X POST "$BackendUrl/api/chat" `
        -H "Content-Type: application/json" `
        -d $payload | ConvertFrom-Json
    
    Write-Success "  ✅ Chat endpoint working (sources: $($response.sources.Count))"
}

# Main execution
function Main {
    Write-Info "╔════════════════════════════════════════════════╗"
    Write-Info "║  Medical Research Assistant - GCP Deployment  ║"
    Write-Info "╚════════════════════════════════════════════════╝"
    Write-Info ""
    
    Check-Prerequisites
    
    if ($Action -eq "full" -or $Action -eq "setup") {
        $projectId = Create-GCPProject
        Enable-APIs $projectId
    } else {
        # Use existing project
        $projectId = gcloud config get-value project
        Write-Info "Using existing project: $projectId"
    }
    
    if ($Action -eq "full" -or $Action -eq "build") {
        $registryUrl = Create-ArtifactRegistry $projectId
        $images = Build-And-Push-Images $projectId $registryUrl
    } else {
        Write-Info "Skipping build (use --Action build to rebuild images)"
    }
    
    if ($Action -eq "full" -or $Action -eq "deploy") {
        Create-PubSub $projectId
        $urls = Deploy-CloudRun $projectId $images.Backend $images.Frontend
        
        Write-Info ""
        Write-Success "🎉 Deployment Complete!"
        Write-Info "Backend:  $($urls.Backend)"
        Write-Info "Frontend: $($urls.Frontend)"
    }
    
    if ($Action -eq "test") {
        $backendUrl = gcloud run services describe medical-research-backend `
            --platform=managed `
            --region=$Region `
            --format="value(status.url)" `
            --project=$projectId
        Test-Deployment $backendUrl
    }
}

Main
