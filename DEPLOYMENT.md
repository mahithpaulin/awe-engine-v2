# AWE Engine v2 - Backend Deployment Guide

## Deployment Platforms

### 1. Railway.io (Recommended for Python)

**Advantages:** Seamless Python support, PostgreSQL integration, simple deployment

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login and deploy
railway login
cd backend
railway init
railway up
```

**Configuration:**
- Database: Add PostgreSQL plugin in Railway dashboard
- Environment: Railway auto-sets DATABASE_URL
- Set other vars: GEMINI_API_KEY, AWE_* settings in dashboard

**Monitoring:**
- Logs: `railway logs`
- Status: Railway dashboard shows health checks

### 2. Fly.io

```bash
# Install Flyctl
curl -L https://fly.io/install.sh | sh

# Initialize and deploy
fly launch --dockerignore=.gitignore
fly secrets set DATABASE_URL=postgresql://...
fly secrets set GEMINI_API_KEY=...
fly deploy
```

**Configuration:**
- PostgreSQL: Use Fly Postgres extension or external database
- Auto-scaling: Configure in fly.toml (min/max regions)

### 3. Docker Compose (Local/Self-Hosted)

```bash
# Create docker-compose.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_USER: awe
      POSTGRES_PASSWORD: password
      POSTGRES_DB: awe_engine
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://awe:password@postgres:5432/awe_engine
      GEMINI_API_KEY: ${GEMINI_API_KEY}
      AWE_LOG_LEVEL: INFO
    depends_on:
      - postgres
    restart: unless-stopped

volumes:
  postgres_data:
```

```bash
# Run
docker-compose up -d
```

### 4. AWS (ECS + RDS)

1. Create RDS PostgreSQL instance
2. Create ECR repository: `aws ecr create-repository --repository-name awe-engine`
3. Build and push image:
   ```bash
   docker build -t awe-engine .
   docker tag awe-engine:latest {account}.dkr.ecr.{region}.amazonaws.com/awe-engine:latest
   docker push {account}.dkr.ecr.{region}.amazonaws.com/awe-engine:latest
   ```
4. Create ECS task definition with environment variables
5. Create ECS service pointing to task definition
6. Configure load balancer (ALB/NLB)

### 5. Heroku

```bash
# Install Heroku CLI
brew tap heroku/brew && brew install heroku

# Login and create app
heroku login
heroku create awe-engine

# Add PostgreSQL
heroku addons:create heroku-postgresql:standard-0 --app awe-engine

# Deploy
git push heroku main

# Set environment variables
heroku config:set GEMINI_API_KEY=... --app awe-engine
```

## Database Setup

### PostgreSQL Connection String Formats

**Local:**
```
postgresql://user:password@localhost:5432/awe_engine
```

**Railway:**
```
# Auto-provided as DATABASE_URL in dashboard
```

**AWS RDS:**
```
postgresql://user:password@host.region.rds.amazonaws.com:5432/awe_engine
```

**Supabase:**
```
postgresql://user:password@db.project.supabase.co:5432/postgres
```

### Verifying Database Connection

```bash
# Test from command line
psql $DATABASE_URL -c "SELECT version();"

# Inside Python
import asyncpg
pool = await asyncpg.create_pool(DATABASE_URL)
await pool.execute("SELECT version();")
```

## Environment Variables

**Required:**
- `DATABASE_URL` - PostgreSQL connection string

**Optional:**
- `GEMINI_API_KEY` - For live AI generation (deterministic mock works without it)
- `AWE_RENDER_RADIUS` - Chunk load distance (default: 2)
- `AWE_LOG_LEVEL` - Logging level (default: INFO)
- `AWE_CORS_ORIGINS` - Allowed CORS origins (default: *)

## Health Checks & Monitoring

All deployment platforms support HTTP health checks:

```
GET http://your-backend.com/health
Response: { "status": "ok", "version": "2.0.0" }
```

### Logging

Backend logs to stdout. Configure aggregation:
- **Railway**: Built-in logging in dashboard
- **Fly**: `fly logs -a app-name`
- **Docker**: `docker logs container-id`
- **ECS**: CloudWatch logs
- **Heroku**: `heroku logs --tail`

### Performance Tuning

1. **PostgreSQL Connection Pool:**
   - Asyncpg default: 5-20 connections
   - Adjust in `awe/persistence.py` if needed

2. **Worker Concurrency:**
   - Uvicorn workers: `--workers N` (default: auto-detect)
   - For CPU-bound: `workers = cpu_count + 1`

3. **Memory Usage:**
   - Blueprint cache size: `AWE_BLUEPRINT_CACHE_SIZE`
   - Default 512 blueprints ≈ 50-100MB
   - Adjust based on available memory

## Scaling Strategy

### Horizontal Scaling

Multiple backend instances behind load balancer:
- Each instance manages its own chunk cache
- PostgreSQL acts as shared source of truth
- WebSocket sessions sticky-routed to instance

### Vertical Scaling

Single instance with higher resources:
- Increase PostgreSQL pool size
- Increase blueprint cache size
- Increase memory allocation

### Caching Strategy

- **Local (in-memory):** Fast, limited to cache size
- **Redis (optional future):** Shared cache across instances
- **Database:** Persistent, always available

## CI/CD Pipeline Example

```yaml
# .github/workflows/deploy.yml
name: Deploy AWE Engine Backend
on:
  push:
    branches: [main]
    paths: [backend/**]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to Railway
        run: |
          npm install -g @railway/cli
          railway link ${{ secrets.RAILWAY_PROJECT_ID }}
          cd backend
          railway up

# Set secrets in GitHub:
# - RAILWAY_PROJECT_ID
# - GEMINI_API_KEY (Railway environment var)
```

## Monitoring & Alerts

### Key Metrics to Monitor

1. **Engine Health:**
   - Chunk generation time (avg_ms < 200ms)
   - Blueprint cache hit rate (> 50%)
   - Active chunk count

2. **System Resources:**
   - CPU usage (target < 70%)
   - Memory usage (monitor for leaks)
   - Database connection count

3. **API Performance:**
   - Request latency (p99 < 500ms)
   - Error rate (< 1%)
   - WebSocket connection count

### Alerting Example (with Railway)

In dashboard, set alerts for:
- CPU > 80%
- Memory > 90%
- Restart count > 3 in 1 hour
- HTTP health check failures

## Rollback & Disaster Recovery

### Quick Rollback

```bash
# Railway
railway rollback

# Fly
fly releases
fly releases rollback

# Docker Compose
docker-compose down
docker-compose up -d
```

### Database Backups

```bash
# Manual backup
pg_dump $DATABASE_URL > backup.sql

# Restore
psql $DATABASE_URL < backup.sql

# Railway: Automated backups in dashboard
# Fly: Managed backups with Fly Postgres
```

## Troubleshooting Deployment

### Connection refused on startup
- Check DATABASE_URL is correct
- Verify database exists and is accessible
- Check firewall/security group allows connections

### Out of memory
- Reduce `AWE_BLUEPRINT_CACHE_SIZE`
- Increase container memory limits
- Monitor logs for memory leaks

### Slow chunk generation
- Check Gemini API quota/throttling
- Verify `AWE_GENERATION_TIMEOUT_S` not too low
- Check database query performance

### WebSocket disconnections
- Verify load balancer supports WebSocket
- Check `AWE_HEARTBEAT_INTERVAL_S` setting
- Monitor connection pool exhaustion

## Cost Estimates

**Typical Setup (100 concurrent players):**
- Backend compute: $10-50/month
- PostgreSQL: $15-50/month
- Gemini API: $0-100/month (depends on usage)
- Total: $25-200/month

**Optimizations:**
- Use deterministic mock (no Gemini cost)
- Increase cache size to reduce AI calls
- Shared PostgreSQL instance with other projects
