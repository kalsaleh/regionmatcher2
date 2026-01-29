# Region Classifier - Hosting & Deployment Guide

This guide provides comprehensive instructions for hosting and running the Region Classifier tool in various environments.

## Table of Contents

1. [Quick Start (Local Development)](#quick-start-local-development)
2. [Docker Deployment](#docker-deployment)
3. [Cloud Platform Deployments](#cloud-platform-deployments)
   - [Railway](#railway)
   - [Render](#render)
   - [Heroku](#heroku)
   - [AWS (EC2/ECS)](#aws)
   - [Google Cloud Run](#google-cloud-run)
   - [DigitalOcean](#digitalocean)
4. [VPS/Dedicated Server](#vpsdedicated-server)
5. [Environment Variables](#environment-variables)
6. [Database Setup (Supabase)](#database-setup-supabase)
7. [SSL/HTTPS Configuration](#sslhttps-configuration)
8. [Monitoring & Maintenance](#monitoring--maintenance)
9. [Troubleshooting](#troubleshooting)

---

## Quick Start (Local Development)

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm or yarn
- Git

### Step-by-Step Setup

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd regionmatcher2

# 2. Create environment file
cp .env.example .env
# Edit .env with your API keys (see Environment Variables section)

# 3. Start both servers using the startup script
./start.sh
```

Or manually:

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python server.py

# Frontend (new terminal)
cd frontend
npm install
npm start
```

**Access the application:**
- Frontend: http://localhost:3001
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Docker Deployment

### Using Docker Compose (Recommended)

```bash
# 1. Ensure you have a .env file with your API keys
cp .env.example .env
# Edit .env with your values

# 2. Build and start containers
docker-compose up -d --build

# 3. View logs
docker-compose logs -f

# 4. Stop containers
docker-compose down
```

### Building Individual Images

```bash
# Backend
cd backend
docker build -t region-classifier-backend .
docker run -d -p 8000:8000 --env-file ../.env region-classifier-backend

# Frontend
cd frontend
docker build -t region-classifier-frontend \
  --build-arg REACT_APP_BACKEND_URL=http://localhost:8000 .
docker run -d -p 3001:3001 region-classifier-frontend
```

### Production Docker Deployment

```bash
# Use the production compose file
docker-compose -f docker-compose.prod.yml up -d --build

# Scale backend for high load
docker-compose -f docker-compose.prod.yml up -d --scale backend=3
```

---

## Cloud Platform Deployments

### Railway

[Railway](https://railway.app) is excellent for quick deployments.

1. **Create a Railway account** and new project

2. **Deploy Backend:**
   ```bash
   # In the Railway dashboard, create a new service
   # Connect your GitHub repo
   # Set root directory to: backend
   # Set start command: python server.py
   ```

3. **Deploy Frontend:**
   ```bash
   # Create another service
   # Set root directory to: frontend
   # Set build command: npm run build
   # Set start command: npx serve -s build -l 3001
   ```

4. **Add Environment Variables** in Railway dashboard (see Environment Variables section)

5. **Set REACT_APP_BACKEND_URL** to your Railway backend URL

### Render

[Render](https://render.com) provides free hosting with easy setup.

1. **Backend (Web Service):**
   - Connect GitHub repo
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python server.py`
   - Add environment variables

2. **Frontend (Static Site):**
   - Root Directory: `frontend`
   - Build Command: `npm install && npm run build`
   - Publish Directory: `build`
   - Add `REACT_APP_BACKEND_URL` environment variable

### Heroku

```bash
# Install Heroku CLI and login
heroku login

# Create apps
heroku create region-classifier-api
heroku create region-classifier-web

# Backend deployment
cd backend
heroku git:remote -a region-classifier-api
echo "web: python server.py" > Procfile
git add . && git commit -m "Add Procfile"
git push heroku main

# Set environment variables
heroku config:set ANTHROPIC_API_KEY=your_key -a region-classifier-api
heroku config:set GOOGLE_API_KEY=your_key -a region-classifier-api
# ... add all other variables

# Frontend deployment
cd ../frontend
heroku git:remote -a region-classifier-web
heroku buildpacks:set mars/create-react-app -a region-classifier-web
heroku config:set REACT_APP_BACKEND_URL=https://region-classifier-api.herokuapp.com
git push heroku main
```

### AWS

#### EC2 Deployment

```bash
# 1. Launch an EC2 instance (Ubuntu 22.04 recommended)
# 2. SSH into your instance

# Install dependencies
sudo apt update
sudo apt install -y docker.io docker-compose git

# Clone and deploy
git clone <your-repo>
cd regionmatcher2
cp .env.example .env
nano .env  # Add your API keys

# Start with Docker
sudo docker-compose up -d --build
```

#### ECS/Fargate Deployment

1. Push images to ECR:
```bash
# Create ECR repositories
aws ecr create-repository --repository-name region-classifier-backend
aws ecr create-repository --repository-name region-classifier-frontend

# Login to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.<region>.amazonaws.com

# Build and push
docker build -t region-classifier-backend ./backend
docker tag region-classifier-backend:latest <account>.dkr.ecr.<region>.amazonaws.com/region-classifier-backend:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/region-classifier-backend:latest

# Same for frontend
```

2. Create ECS task definitions and services via AWS Console or CloudFormation

### Google Cloud Run

```bash
# Authenticate
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Deploy Backend
cd backend
gcloud run deploy region-classifier-backend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY,GOOGLE_API_KEY=$GOOGLE_API_KEY"

# Deploy Frontend (after building)
cd frontend
npm run build
gcloud run deploy region-classifier-frontend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### DigitalOcean

#### App Platform

1. Create a new App in DigitalOcean App Platform
2. Connect your GitHub repository
3. Configure components:
   - **Backend:** Python, source directory `backend`, run command `python server.py`
   - **Frontend:** Static Site, source directory `frontend`, build command `npm run build`
4. Add environment variables in the dashboard

#### Droplet (VPS)

```bash
# Create a Droplet with Docker pre-installed
# SSH into your droplet

git clone <your-repo>
cd regionmatcher2
cp .env.example .env
nano .env

# Use Docker Compose
docker-compose up -d --build

# Configure firewall
ufw allow 80
ufw allow 443
ufw allow 8000
ufw allow 3001
```

---

## VPS/Dedicated Server

### Ubuntu/Debian Setup

```bash
# 1. Update system
sudo apt update && sudo apt upgrade -y

# 2. Install dependencies
sudo apt install -y python3.11 python3.11-venv python3-pip nodejs npm nginx certbot python3-certbot-nginx

# 3. Clone repository
git clone <your-repo> /opt/regionmatcher2
cd /opt/regionmatcher2

# 4. Setup Backend
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 5. Create systemd service for backend
sudo nano /etc/systemd/system/region-classifier-backend.service
```

**Backend systemd service:**
```ini
[Unit]
Description=Region Classifier Backend
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/regionmatcher2/backend
Environment="PATH=/opt/regionmatcher2/backend/venv/bin"
EnvironmentFile=/opt/regionmatcher2/.env
ExecStart=/opt/regionmatcher2/backend/venv/bin/python server.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# 6. Setup Frontend
cd /opt/regionmatcher2/frontend
npm install
npm run build

# 7. Configure Nginx
sudo nano /etc/nginx/sites-available/region-classifier
```

**Nginx configuration:**
```nginx
server {
    listen 80;
    server_name yourdomain.com;

    # Frontend
    location / {
        root /opt/regionmatcher2/frontend/build;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_cache_bypass $http_upgrade;
    }

    location /health {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

```bash
# 8. Enable site and start services
sudo ln -s /etc/nginx/sites-available/region-classifier /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
sudo systemctl enable --now region-classifier-backend

# 9. Setup SSL with Let's Encrypt
sudo certbot --nginx -d yourdomain.com
```

---

## Environment Variables

Create a `.env` file with the following variables:

```bash
# Required: AI Provider API Keys (at least one)
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx
GOOGLE_API_KEY=AIzaSyxxxxxxxxxxxxxxxxx
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxx

# Required: Supabase Configuration
VITE_SUPABASE_URL=https://xxxxxxxxxxxxx.supabase.co
VITE_SUPABASE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.xxxxx

# Optional: Server Configuration
HOST=0.0.0.0
PORT=8000
DEBUG=false
MAX_CONCURRENT_REQUESTS=12

# Optional: CORS (comma-separated list of allowed origins)
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Frontend (build-time variable)
REACT_APP_BACKEND_URL=https://api.yourdomain.com
```

### Getting API Keys

| Provider | How to Get |
|----------|-----------|
| Anthropic (Claude) | [console.anthropic.com](https://console.anthropic.com) |
| Google (Gemini) | [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey) |
| OpenAI (ChatGPT) | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| Supabase | [supabase.com/dashboard](https://supabase.com/dashboard) - Create project, go to Settings > API |

---

## Database Setup (Supabase)

1. **Create a Supabase project** at [supabase.com](https://supabase.com)

2. **Run the migration** (in Supabase SQL Editor):

```sql
-- Create accounts table for classification results
CREATE TABLE IF NOT EXISTS accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    url TEXT,
    domain TEXT,
    headquarters TEXT,
    employees TEXT,
    region TEXT,
    short_justification TEXT,
    justification TEXT,
    method_used TEXT,
    confidence TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create enrichment_data table for company enrichment
CREATE TABLE IF NOT EXISTS enrichment_data (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    url TEXT,
    founding_date TEXT,
    founding_country TEXT,
    headquarters TEXT,
    hq_country TEXT,
    description TEXT,
    employee_count TEXT,
    employee_range TEXT,
    funding_data TEXT,
    funding_stage TEXT,
    revenue TEXT,
    revenue_range TEXT,
    business_type TEXT,
    revenue_model TEXT,
    stage TEXT,
    method_used TEXT,
    sam_score DECIMAL,
    sam_score_breakdown JSONB,
    data_confidence DECIMAL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX idx_accounts_name ON accounts(name);
CREATE INDEX idx_accounts_created_at ON accounts(created_at DESC);
CREATE INDEX idx_enrichment_name ON enrichment_data(name);
CREATE INDEX idx_enrichment_created_at ON enrichment_data(created_at DESC);

-- Enable Row Level Security (optional but recommended)
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE enrichment_data ENABLE ROW LEVEL SECURITY;

-- Create policies for anonymous access (adjust as needed)
CREATE POLICY "Allow anonymous read" ON accounts FOR SELECT USING (true);
CREATE POLICY "Allow anonymous insert" ON accounts FOR INSERT WITH CHECK (true);
CREATE POLICY "Allow anonymous delete" ON accounts FOR DELETE USING (true);

CREATE POLICY "Allow anonymous read" ON enrichment_data FOR SELECT USING (true);
CREATE POLICY "Allow anonymous insert" ON enrichment_data FOR INSERT WITH CHECK (true);
CREATE POLICY "Allow anonymous delete" ON enrichment_data FOR DELETE USING (true);
```

3. **Get your credentials** from Settings > API

---

## SSL/HTTPS Configuration

### Using Let's Encrypt (Recommended for VPS)

```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### Using Cloudflare (Recommended for simplicity)

1. Add your domain to Cloudflare
2. Update nameservers at your registrar
3. Enable "Full (strict)" SSL mode
4. Cloudflare handles SSL automatically

### Self-signed (Development only)

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/server.key \
  -out nginx/ssl/server.crt
```

---

## Monitoring & Maintenance

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# Response: {"status":"healthy","version":"2.0.0"}
```

### Viewing Logs

```bash
# Docker
docker-compose logs -f backend
docker-compose logs -f frontend

# Systemd
sudo journalctl -u region-classifier-backend -f
```

### Updating the Application

```bash
# Pull latest changes
git pull origin main

# Docker update
docker-compose down
docker-compose up -d --build

# VPS update
sudo systemctl stop region-classifier-backend
cd /opt/regionmatcher2/backend
source venv/bin/activate
pip install -r requirements.txt
cd ../frontend
npm install
npm run build
sudo systemctl start region-classifier-backend
```

### Backup Database

```bash
# Supabase handles backups automatically
# For manual export, use Supabase dashboard or:
pg_dump -h db.xxxxx.supabase.co -U postgres -d postgres > backup.sql
```

---

## Troubleshooting

### Common Issues

**1. Backend won't start**
```bash
# Check logs
docker-compose logs backend
# or
sudo journalctl -u region-classifier-backend

# Verify environment variables
cat .env
```

**2. CORS errors**
```bash
# Ensure CORS_ORIGINS includes your frontend URL
CORS_ORIGINS=http://localhost:3001,https://yourdomain.com
```

**3. API key errors**
```bash
# Test API keys individually
curl -H "Authorization: Bearer $ANTHROPIC_API_KEY" https://api.anthropic.com/v1/messages
```

**4. Database connection issues**
- Verify Supabase URL and key are correct
- Check if RLS policies allow access
- Ensure tables exist

**5. Frontend can't reach backend**
- Verify `REACT_APP_BACKEND_URL` is set correctly at build time
- Check firewall rules
- Ensure backend is running and accessible

### Getting Help

- Check existing [documentation](./README.md)
- Review [API documentation](http://localhost:8000/docs) when running locally
- Open an issue on GitHub

---

## Cost Estimates

| Platform | Free Tier | Paid Estimate (Monthly) |
|----------|-----------|------------------------|
| Railway | $5 credit | $10-50 |
| Render | Free tier available | $7-25 |
| Heroku | Limited free | $14-50 |
| DigitalOcean | - | $12-48 (Droplet) |
| AWS EC2 | Free tier 1 year | $10-100+ |
| Google Cloud Run | Generous free tier | $5-50 |
| Supabase | Free tier (500MB) | $25+ |

**Note:** AI API costs are additional and depend on usage. Typical costs:
- Claude: ~$0.003 per 1K input tokens, ~$0.015 per 1K output tokens
- GPT-4o: ~$0.005 per 1K input tokens, ~$0.015 per 1K output tokens
- Gemini: Free tier available, paid ~$0.00025 per 1K characters
