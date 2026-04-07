# API Deployment Guide

## Complete guide for deploying the Question Retrieval API for production use with Spring Boot

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Deployment Options](#deployment-options)
3. [Production Setup](#production-setup)
4. [Spring Boot Integration](#spring-boot-integration)
5. [Monitoring & Observability](#monitoring--observability)
6. [Security Best Practices](#security-best-practices)
7. [Scaling & Performance](#scaling--performance)

---

## Architecture Overview

```
┌─────────────────────┐
│  Spring Boot App    │
│  (Port 8080)        │
└──────────┬──────────┘
           │ HTTP REST
           ↓
┌─────────────────────┐      ┌──────────────┐
│  Nginx (Optional)   │      │   Redis      │
│  Reverse Proxy      │      │ Rate Limiting│
└──────────┬──────────┘      └──────┬───────┘
           │                        │
           ↓                        │
┌─────────────────────┐            │
│  Flask API          │←───────────┘
│  Question Retrieval │
│  (Port 5000)        │
└──────────┬──────────┘
           │
           ↓
┌─────────────────────┐
│  Data Files         │
│  - questions.json   │
│  - embeddings.npy   │
└─────────────────────┘
```

---

## Deployment Options

### Option 1: Standalone (Simplest)

**Best for**: Development, small deployments, single server

```bash
# Just run Flask directly
python api/flask_api.py
```

**Pros**: Easy setup, no dependencies  
**Cons**: Not production-ready, single-threaded, no auto-restart

---

### Option 2: Gunicorn + Systemd (Recommended for VPS)

**Best for**: Production on a single server (VPS, EC2, etc.)

```bash
# Install
pip install gunicorn gevent

# Run with Gunicorn
gunicorn --bind 0.0.0.0:5000 \
         --workers 4 \
         --worker-class gevent \
         api.flask_api:app
```

**Pros**: Production-ready, multi-worker, auto-restart with systemd  
**Cons**: Single server, manual scaling

---

### Option 3: Docker (Recommended for Teams)

**Best for**: Consistent deployments, multiple environments, CI/CD

```bash
# Build
docker build -t question-api -f deployment/Dockerfile .

# Run
docker run -p 5000:5000 \
           -e API_KEYS=your-key \
           -v $(pwd)/data:/var/data \
           question-api
```

**Pros**: Isolated environment, reproducible, easy scaling  
**Cons**: Requires Docker knowledge

---

### Option 4: Docker Compose (Recommended for Full Stack)

**Best for**: Complete stack with Nginx, Redis, monitoring

```bash
# Start everything
docker-compose -f deployment/docker-compose.yml up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f question-api
```

**Pros**: Complete production stack, easy to manage  
**Cons**: More complex initial setup

---

## Production Setup

### Step 1: Prepare Environment

```bash
# Create directories
sudo mkdir -p /opt/question-retrieval-api
sudo mkdir -p /var/data/question_retrieval
sudo mkdir -p /var/log/question_retrieval

# Create user
sudo useradd -r -s /bin/false appuser

# Set permissions
sudo chown -R appuser:appuser /opt/question-retrieval-api
sudo chown -R appuser:appuser /var/data/question_retrieval
sudo chown -R appuser:appuser /var/log/question_retrieval
```

### Step 2: Install Application

```bash
cd /opt/question-retrieval-api

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r api/requirements.txt
```

### Step 3: Configure

**Create `.env` file**:
```bash
# /opt/question-retrieval-api/.env

ENVIRONMENT=production
API_KEYS=springboot-prod-key-1,springboot-prod-key-2
PORT=5000
LOG_LEVEL=INFO

# Data paths
QUESTIONS_PATH=/var/data/question_retrieval/questions.json
EMBEDDINGS_PATH=/var/data/question_retrieval/embeddings.npy

# CORS (Spring Boot origin)
ALLOWED_ORIGINS=http://localhost:8080,https://app.yourcompany.com

# Rate limiting (if using Redis)
# REDIS_URL=redis://localhost:6379/0
```

### Step 4: Copy Data Files

```bash
# Copy your questions and embeddings
sudo cp questions.json /var/data/question_retrieval/
sudo cp embeddings.npy /var/data/question_retrieval/

# Set permissions
sudo chown appuser:appuser /var/data/question_retrieval/*
```

### Step 5: Install Systemd Service

```bash
# Copy service file
sudo cp deployment/question-retrieval-api.service /etc/systemd/system/

# Edit API_KEYS in the service file
sudo vim /etc/systemd/system/question-retrieval-api.service

# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable question-retrieval-api

# Start service
sudo systemctl start question-retrieval-api

# Check status
sudo systemctl status question-retrieval-api

# View logs
sudo journalctl -u question-retrieval-api -f
```

### Step 6: Verify Deployment

```bash
# Health check
curl http://localhost:5000/api/health

# Test search (without auth for testing)
curl -X POST http://localhost:5000/api/search \
     -H "Content-Type: application/json" \
     -H "X-API-Key: your-api-key" \
     -d '{"query": "environmental compliance", "top_k": 5}'
```

---

## Spring Boot Integration

### Configure Spring Boot

**application-prod.yml**:
```yaml
question-retrieval:
  api:
    base-url: http://localhost:5000/api  # Or your server IP
    api-key: ${QUESTION_API_KEY}         # From environment
    timeout:
      connect: 3s
      read: 15s
    retry:
      max-attempts: 3
      backoff: 1s
```

### Environment Variable

```bash
# Set API key for Spring Boot
export QUESTION_API_KEY=springboot-prod-key-1

# Run Spring Boot
java -jar your-app.jar
```

### Test Integration

```bash
# Call Spring Boot endpoint which uses Question API
curl http://localhost:8080/api/questions/search?q=permits&limit=5
```

---

## Monitoring & Observability

### Application Logs

**Location**: `/var/log/question_retrieval/`

```bash
# View all logs
tail -f /var/log/question_retrieval/question_retrieval_api.log

# View errors only
tail -f /var/log/question_retrieval/question_retrieval_api_errors.log

# Search for specific errors
grep "ERROR" /var/log/question_retrieval/question_retrieval_api.log

# Check access patterns
grep "POST /api/search" /var/log/question_retrieval/question_retrieval_api.log | wc -l
```

### Metrics Endpoint

```bash
# Get performance metrics
curl http://localhost:5000/api/metrics \
     -H "X-API-Key: your-api-key"
```

**Response**:
```json
{
  "retriever": {
    "total_queries": 1500,
    "success_rate": "98.5%",
    "avg_query_time": 0.042
  },
  "api": {
    "total_queries": 1500,
    "error_rate": 1.5,
    "latency": {
      "avg_ms": 45.2,
      "p95_ms": 85.0,
      "p99_ms": 120.5
    },
    "throughput": {
      "queries_per_second": 12.5
    }
  }
}
```

### Health Monitoring

**Create monitoring script** (`/opt/question-retrieval-api/monitor.sh`):

```bash
#!/bin/bash

# Health check
HEALTH=$(curl -s http://localhost:5000/api/health | jq -r '.status')

if [ "$HEALTH" != "healthy" ]; then
    echo "API is unhealthy!"
    # Send alert (email, Slack, PagerDuty, etc.)
    curl -X POST https://hooks.slack.com/services/YOUR/WEBHOOK/URL \
         -H 'Content-Type: application/json' \
         -d "{\"text\":\"Question API is unhealthy: $HEALTH\"}"
fi
```

**Add to crontab** (run every 5 minutes):
```bash
*/5 * * * * /opt/question-retrieval-api/monitor.sh
```

---

## Security Best Practices

### 1. API Key Management

**Generate strong API keys**:
```bash
# Generate random API key
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Rotate keys regularly**:
```bash
# Update environment
export API_KEYS=new-key-1,new-key-2,old-key-1  # Keep old key temporarily

# Reload service
sudo systemctl reload question-retrieval-api

# After clients migrate, remove old key
export API_KEYS=new-key-1,new-key-2
```

### 2. HTTPS with Nginx

**Install Nginx**:
```bash
sudo apt-get install nginx certbot python3-certbot-nginx
```

**Configure** (`/etc/nginx/sites-available/question-api`):
```nginx
server {
    listen 80;
    server_name api.yourcompany.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourcompany.com;
    
    # SSL certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/api.yourcompany.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourcompany.com/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    
    # Proxy to Flask
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req zone=api burst=20 nodelay;
}
```

**Enable and get SSL**:
```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/question-api /etc/nginx/sites-enabled/

# Get SSL certificate
sudo certbot --nginx -d api.yourcompany.com

# Test configuration
sudo nginx -t

# Reload
sudo systemctl reload nginx
```

### 3. Firewall

```bash
# Allow only necessary ports
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw allow 8080/tcp # Spring Boot (if on same server)

# Block direct access to Flask port
sudo ufw deny 5000/tcp

# Enable firewall
sudo ufw enable
```

---

## Scaling & Performance

### Vertical Scaling (Single Server)

**Increase workers** in `question-retrieval-api.service`:
```
--workers 8  # 2x CPU cores recommended
```

**Resource allocation**:
- **4 CPU cores**: 8 workers
- **8 GB RAM**: Sufficient for 100K questions
- **SSD**: Faster model loading

### Horizontal Scaling (Multiple Servers)

**Load balancer** (Nginx):
```nginx
upstream question_api {
    least_conn;  # Distribute to least busy server
    server 10.0.1.10:5000;
    server 10.0.1.11:5000;
    server 10.0.1.12:5000;
}

server {
    listen 443 ssl;
    server_name api.yourcompany.com;
    
    location / {
        proxy_pass http://question_api;
    }
}
```

### Caching (Redis)

**Install Redis**:
```bash
sudo apt-get install redis-server
```

**Enable in Flask** (`flask_api.py`):
```python
# Change rate limiter storage
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    storage_uri="redis://localhost:6379"  # Use Redis instead of memory
)
```

**Cache frequent queries** (add to Spring Boot):
```java
@Cacheable(value = "questionSearch", key = "#query")
public SearchResponse search(String query) {
    // ...
}
```

### Performance Tuning

**Monitor slow queries**:
```bash
# Check P95 latency
curl http://localhost:5000/api/metrics -H "X-API-Key: key" | jq '.api.latency.p95_ms'
```

**If > 100ms**:
- Add FAISS indexing for >10K questions
- Use GPU for encoding (if available)
- Increase batch size in model config

---

## Troubleshooting

### API Not Starting

```bash
# Check service status
sudo systemctl status question-retrieval-api

# View recent logs
sudo journalctl -u question-retrieval-api -n 100

# Common issues:
# 1. Missing data files
# 2. Wrong permissions
# 3. Port already in use
```

### High Error Rate

```bash
# Check error logs
tail -50 /var/log/question_retrieval/question_retrieval_api_errors.log

# Common causes:
# 1. Invalid queries (validation)
# 2. Missing embeddings
# 3. Model loading failure
```

### Slow Response Times

```bash
# Check metrics
curl http://localhost:5000/api/metrics -H "X-API-Key: key"

# Solutions:
# 1. Increase workers
# 2. Add caching
# 3. Optimize similarity calculation
```

---

## Summary

**You now have**:
✅ Production-ready Flask API with authentication & rate limiting  
✅ Complete Spring Boot integration with Java client  
✅ Multiple deployment options (Systemd, Docker, Compose)  
✅ Comprehensive monitoring & logging  
✅ Security best practices (HTTPS, firewall, key rotation)  
✅ Scaling strategies (vertical & horizontal)  

**Next steps**:
1. Choose deployment method
2. Set up production environment
3. Configure Spring Boot integration
4. Deploy and monitor
5. Scale as needed

Your Spring Boot application can now seamlessly consume the Question Retrieval API in production! 🚀
