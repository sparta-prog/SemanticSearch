# Production Deployment Guide

## Overview

This guide covers deploying the Question Retrieval System to production with proper logging, monitoring, error handling, and operational best practices.

## Table of Contents

1. [Logging in Production](#logging-in-production)
2. [Exception Handling](#exception-handling)
3. [Configuration Management](#configuration-management)
4. [Monitoring & Metrics](#monitoring--metrics)
5. [Deployment Checklist](#deployment-checklist)
6. [Operational Procedures](#operational-procedures)
7. [Troubleshooting](#troubleshooting)

---

## Logging in Production

### How Python Logging Works

Python's `logging` module provides a flexible framework for emitting log messages:

```
┌─────────────────┐
│  Your Code      │
│  logger.info()  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Logger       │  (Named logger instance)
│  (__name__)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Handlers      │  (Where logs go)
│  - Console      │
│  - File         │
│  - Syslog       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Formatters    │  (How logs look)
│  Timestamp      │
│  Level          │
│  Message        │
└─────────────────┘
```

### Log Levels

| Level | Numeric Value | When to Use |
|-------|--------------|-------------|
| DEBUG | 10 | Detailed info for diagnosing problems |
| INFO | 20 | Confirmation things are working as expected |
| WARNING | 30 | Something unexpected, but still working |
| ERROR | 40 | Error occurred, function failed |
| CRITICAL | 50 | Serious error, program may crash |

### Our Logging Setup

**File**: `config/logging_config.py`

We use multiple handlers:

1. **Console Handler** - For development/debugging
   - Outputs to stdout
   - Simple format
   - Level: INFO

2. **Rotating File Handler** - Main application logs
   - File: `logs/question_retrieval.log`
   - Rotates at 10MB
   - Keeps 5 backup files
   - Level: DEBUG

3. **Error File Handler** - Errors only
   - File: `logs/question_retrieval_errors.log`
   - Separates errors for easy review
   - Level: ERROR

4. **Timed Rotating Handler** - Daily logs
   - File: `logs/question_retrieval_daily.log`
   - Creates new file each day
   - Keeps 30 days of history
   - Level: INFO

### Using Logging in Your Code

```python
from config.logging_config import ProductionLogger
import logging

# Initialize logging (once at startup)
ProductionLogger(app_name="question_retrieval", log_level="INFO")

# Get logger for your module
logger = logging.getLogger(__name__)

# Log messages
logger.debug("Detailed debugging info")
logger.info("Normal operation info")
logger.warning("Something unexpected")
logger.error("Error occurred")
logger.critical("System failure")

# Log with exception traceback
try:
    risky_operation()
except Exception as e:
    logger.error("Operation failed", exc_info=True)  # Includes full traceback
```

### Log File Locations

```
logs/
├── question_retrieval.log          # All logs (rotates at 10MB)
├── question_retrieval.log.1        # Backup 1
├── question_retrieval.log.2        # Backup 2
├── question_retrieval_errors.log   # Errors only
├── question_retrieval_daily.log    # Today's logs
└── question_retrieval_daily.log.2024-04-01  # Yesterday's logs
```

### Log Rotation

**Why it's important**: Prevents logs from filling disk space

**How it works**:
- **Size-based**: When file reaches 10MB, rename it and start new one
- **Time-based**: At midnight, create new daily log file
- **Retention**: Old logs automatically deleted after limit (5 files or 30 days)

**Manual rotation** (if needed):
```bash
# Archive current logs
mv logs/question_retrieval.log logs/archive/question_retrieval_$(date +%Y%m%d).log

# System will create new log file automatically
```

---

## Exception Handling

### Exception Hierarchy

We use custom exceptions for clarity:

```python
QuestionRetrieverError           # Base exception
├── DataLoadError               # File loading issues
├── EmbeddingError              # Model/embedding issues
└── SearchError                 # Search operation failures
```

### Best Practices

**1. Catch Specific Exceptions**

```python
# ❌ BAD - Too broad
try:
    result = search_query(query)
except Exception as e:
    pass  # What went wrong?

# ✅ GOOD - Specific handling
try:
    result = search_query(query)
except DataLoadError as e:
    logger.error(f"Could not load data: {e}")
    # Try to recover or fail gracefully
except SearchError as e:
    logger.error(f"Search failed: {e}")
    return []  # Return empty results
```

**2. Log Before Re-raising**

```python
try:
    process_data()
except ValueError as e:
    logger.error(f"Invalid data: {e}", exc_info=True)
    raise  # Re-raise so caller knows it failed
```

**3. Use Context in Error Messages**

```python
# ❌ BAD
logger.error("Failed")

# ✅ GOOD
logger.error(
    f"Failed to search query '{query}' with top_k={top_k}",
    extra={'query': query, 'top_k': top_k}
)
```

**4. Fail Gracefully**

```python
def search_by_query(query):
    try:
        # Try to search
        return _perform_search(query)
    except SearchError as e:
        logger.error(f"Search failed: {e}")
        # Return empty results instead of crashing
        return []
```

### Exception Logging

```python
try:
    dangerous_operation()
except Exception as e:
    logger.error(
        "Operation failed",
        exc_info=True,  # ← Includes full stack trace
        extra={
            'user_id': user_id,
            'operation': 'search',
            'params': params
        }
    )
```

**Log output will include**:
```
2024-04-06 10:30:45 | ERROR | Operation failed
Traceback (most recent call last):
  File "app.py", line 42, in search
    result = process(data)
  File "processor.py", line 15, in process
    return transform(data)
ValueError: Invalid data format
Extra context: {'user_id': 123, 'operation': 'search', ...}
```

---

## Configuration Management

### Environment-Based Configuration

**File**: `config/config.py`

We support multiple environments:

```python
# Development
ENVIRONMENT=development python app.py

# Staging
ENVIRONMENT=staging python app.py

# Production
ENVIRONMENT=production python app.py
```

### Configuration Hierarchy

Settings are loaded in this order (later overrides earlier):

1. **Defaults** (in code)
2. **Config file** (`config/{environment}.json`)
3. **Environment variables** (highest priority)

### Example Configuration

**config/production.json**:
```json
{
  "environment": "production",
  "database": {
    "questions_path": "/var/data/questions.json",
    "embeddings_path": "/var/data/embeddings.npy",
    "auto_backup": true
  },
  "logging": {
    "log_level": "INFO",
    "log_dir": "/var/log/question_retrieval",
    "console_output": false
  },
  "performance": {
    "enable_metrics": true
  },
  "security": {
    "rate_limit_enabled": true,
    "rate_limit_per_minute": 100
  }
}
```

### Using Configuration

```python
from config.config import get_config

# Get configuration
config = get_config()  # Auto-detects environment

# Access settings
questions_path = config.database.questions_path
log_level = config.logging.log_level
enable_metrics = config.performance.enable_metrics

# Validate configuration
if not config.validate():
    raise RuntimeError("Invalid configuration")
```

### Environment Variables

Override any setting via environment:

```bash
# Override log level
export LOG_LEVEL=DEBUG

# Override data paths
export QUESTIONS_PATH=/custom/path/questions.json
export EMBEDDINGS_PATH=/custom/path/embeddings.npy

# Run app
python app.py
```

---

## Monitoring & Metrics

### Performance Monitoring

**File**: `monitoring/metrics.py`

Track system performance:

```python
from monitoring.metrics import PerformanceMonitor

monitor = PerformanceMonitor()

# Record each query
duration_ms = 45.2
success = True
monitor.record_query(duration_ms, success, query_text)

# Get statistics
stats = monitor.get_stats()
print(stats)
```

**Output**:
```json
{
  "total_queries": 1000,
  "success_count": 950,
  "error_count": 50,
  "error_rate": 5.0,
  "latency": {
    "avg_ms": 42.5,
    "min_ms": 15.2,
    "max_ms": 250.1,
    "p50_ms": 38.0,
    "p95_ms": 85.2,
    "p99_ms": 120.5
  },
  "throughput": {
    "queries_per_second": 15.3
  }
}
```

### Alerts

**File**: `monitoring/metrics.py`

Automatic alerting when thresholds exceeded:

```python
from monitoring.metrics import AlertManager

alert_manager = AlertManager(error_rate_threshold=5.0)

# Check for alerts
alerts = alert_manager.check_alerts(stats)

for alert in alerts:
    print(f"{alert['severity']}: {alert['message']}")
    # Send to notification system (Slack, PagerDuty, etc.)
```

### Health Checks

```python
# Check system health
health = retriever.health_check()

if health['status'] != 'healthy':
    logger.critical(f"System unhealthy: {health}")
    # Alert operations team
```

**Health check response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-04-06T10:30:45",
  "checks": {
    "questions_loaded": true,
    "embeddings_loaded": true,
    "data_consistent": true,
    "model_loaded": true,
    "questions_file_exists": true,
    "embeddings_file_exists": true
  }
}
```

### Metrics Export

Export metrics for monitoring tools:

```python
from monitoring.metrics import MetricsExporter

# Prometheus format
prometheus_metrics = MetricsExporter.to_prometheus(stats)

# JSON format
json_metrics = MetricsExporter.to_json(stats)

# CloudWatch format
cloudwatch_metrics = MetricsExporter.to_cloudwatch(stats)
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] All tests passing
- [ ] Configuration files created for production
- [ ] Environment variables documented
- [ ] Log directories created with correct permissions
- [ ] Data files backed up
- [ ] Dependencies documented in requirements.txt
- [ ] Security review completed
- [ ] Performance testing done

### Deployment Steps

1. **Setup Environment**
   ```bash
   # Create directories
   mkdir -p /var/data/question_retrieval
   mkdir -p /var/log/question_retrieval
   mkdir -p /var/backups/question_retrieval
   
   # Set permissions
   chown -R appuser:appuser /var/data/question_retrieval
   chown -R appuser:appuser /var/log/question_retrieval
   ```

2. **Install Dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure**
   ```bash
   # Copy production config
   cp config/production.example.json config/production.json
   
   # Edit with actual values
   vim config/production.json
   
   # Set environment
   export ENVIRONMENT=production
   ```

4. **Initialize Data**
   ```bash
   # Copy questions
   cp questions.json /var/data/question_retrieval/
   
   # Generate embeddings
   python scripts/generate_embeddings.py
   ```

5. **Start Application**
   ```bash
   # Test startup
   python app.py
   
   # If using systemd
   sudo systemctl start question-retrieval
   sudo systemctl enable question-retrieval
   ```

### Post-Deployment

- [ ] Health check endpoint responding
- [ ] Logs being written correctly
- [ ] Metrics being collected
- [ ] Alerts configured
- [ ] Backup job scheduled
- [ ] Monitoring dashboards configured
- [ ] Documentation updated

---

## Operational Procedures

### Daily Operations

**1. Check Logs**
```bash
# Check for errors
tail -f /var/log/question_retrieval/question_retrieval_errors.log

# Check recent activity
tail -100 /var/log/question_retrieval/question_retrieval.log
```

**2. Monitor Metrics**
```bash
# Get current stats
python -c "
from models.production_retriever import ProductionQuestionRetriever
r = ProductionQuestionRetriever()
print(r.get_metrics())
"
```

**3. Health Check**
```bash
# Manual health check
python -c "
from models.production_retriever import ProductionQuestionRetriever
r = ProductionQuestionRetriever()
print(r.health_check())
"
```

### Adding Questions

```bash
# Interactive
python scripts/add_questions.py --interactive

# From file
python scripts/add_questions.py --file new_questions.json

# Regenerate embeddings after bulk add
python scripts/generate_embeddings.py
```

### Backup & Recovery

**Automated Backup** (run daily via cron):
```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d)
BACKUP_DIR="/var/backups/question_retrieval"

# Backup data files
cp /var/data/question_retrieval/questions.json \
   $BACKUP_DIR/questions_$DATE.json

cp /var/data/question_retrieval/embeddings.npy \
   $BACKUP_DIR/embeddings_$DATE.npy

# Compress
gzip $BACKUP_DIR/*_$DATE.*

# Delete backups older than 30 days
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
```

**Recovery**:
```bash
# Restore from backup
gunzip /var/backups/question_retrieval/questions_20240401.json.gz
cp /var/backups/question_retrieval/questions_20240401.json \
   /var/data/question_retrieval/questions.json

# Regenerate embeddings
python scripts/generate_embeddings.py
```

---

## Troubleshooting

### High Error Rate

**Symptoms**: Error rate > 5%

**Check**:
```bash
# View recent errors
tail -100 logs/question_retrieval_errors.log

# Get error breakdown
python -c "
from monitoring.metrics import PerformanceMonitor
m = PerformanceMonitor()
errors = m.get_recent_errors(20)
for e in errors: print(e)
"
```

**Solutions**:
- Check data file integrity
- Verify embeddings match questions
- Review query patterns for invalid inputs

### Slow Queries

**Symptoms**: P95 latency > 100ms

**Check**:
```python
from monitoring.metrics import PerformanceMonitor
m = PerformanceMonitor()
slow = m.get_slow_queries(10)
for q in slow:
    print(f"{q['duration_ms']}ms: {q['query']}")
```

**Solutions**:
- Add FAISS indexing for large datasets
- Optimize similarity calculation
- Consider caching frequent queries

### Out of Memory

**Symptoms**: Application crashes, OOM errors

**Check**:
```bash
# Check memory usage
ps aux | grep python

# Check embedding size
ls -lh /var/data/question_retrieval/embeddings.npy
```

**Solutions**:
- Use smaller embedding model
- Process in batches
- Add more RAM
- Use memory profiler: `python -m memory_profiler app.py`

### Log Files Filling Disk

**Check**:
```bash
du -sh logs/
df -h /var/log
```

**Solutions**:
- Verify log rotation is working
- Reduce retention (fewer backup files)
- Lower log level in production (INFO instead of DEBUG)

---

## Summary

This production system includes:

✅ **Comprehensive Logging**
- Multiple log files with rotation
- Separate error logs
- Daily logs with 30-day retention

✅ **Exception Handling**
- Custom exception hierarchy
- Graceful error recovery
- Detailed error context

✅ **Configuration Management**
- Environment-based configs
- Override via environment variables
- Validation before startup

✅ **Monitoring & Metrics**
- Performance tracking
- Automated alerting
- Health checks
- Metrics export (Prometheus, CloudWatch)

✅ **Operational Excellence**
- Backup procedures
- Recovery procedures
- Troubleshooting guides
- Deployment checklist

**Next Steps**: Review each section, customize for your infrastructure, and test in staging before production deployment.
