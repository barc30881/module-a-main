# Worker Package - Celery Background Tasks

This package contains Celery background tasks for asynchronous MOD56 to MOD80 processing.

## Overview

The worker processes MOD56 product data and generates MOD80 marketing recommendations using:
- **Celery**: Distributed task queue
- **Redis**: Message broker and result backend
- **Pydantic**: Data validation with MOD schemas

## Architecture

```
worker/
├── __init__.py          # Package initialization
├── celery_app.py        # Celery configuration
├── tasks.py             # Task definitions
└── README.md            # This file
```

## Setup

### 1. Install Dependencies

```bash
poetry install
```

Required packages:
- `celery>=5.3.0`
- `redis>=5.0.0`
- `pandas>=2.1.0`
- `pydantic>=2.0.0`

### 2. Start Redis

Using Docker Compose (recommended):
```bash
docker-compose up redis -d
```

Or standalone Redis:
```bash
redis-server
```

### 3. Start Celery Worker

```bash
celery -A worker.celery_app.app worker -l info
```

Advanced options:
```bash
# With concurrency
celery -A worker.celery_app.app worker -l info --concurrency=4

# With specific queues
celery -A worker.celery_app.app worker -l info -Q default,high_priority

# With autoscaling
celery -A worker.celery_app.app worker -l info --autoscale=10,3
```

## Tasks

### `process_mod56_to_mod80`

Process MOD56 product data and generate MOD80 marketing recommendations.

**Arguments:**
- `job_id` (str): Unique job identifier for tracking
- `mod56_data` (Dict): MOD56 product data (validated dict)

**Returns:**
- Dict containing job status and MOD80 recommendations

**Example:**
```python
from worker.tasks import process_mod56_to_mod80

# Enqueue task
result = process_mod56_to_mod80.delay(
    job_id="job_123",
    mod56_data={
        "mod56_batch": "batch_001",
        "timestamp": "2024-01-15T10:00:00Z",
        "products": [...]
    }
)

# Check status
print(result.status)  # 'PENDING', 'STARTED', 'SUCCESS', 'FAILURE'

# Get result (blocks until complete)
output = result.get(timeout=300)
print(output['status'])  # 'completed'
```

## Task Flow

1. **Validate Input**: MOD56 schema validation using Pydantic
2. **Extract Features**: Process JSON and create feature DataFrame
3. **Generate Recommendations**: Call GenAI (placeholder for Week 3)
4. **Format Output**: Convert to MOD80 schema
5. **Store Results**: Save to database (placeholder for Day 8)

## Configuration

### Environment Variables

Required:
```bash
REDIS_URL=redis://localhost:6379/0
```

Optional:
```bash
# Celery settings (defaults in celery_app.py)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### Celery Settings

Configured in `celery_app.py`:
- **Serializer**: JSON (secure, cross-language)
- **Timezone**: UTC
- **Task time limit**: 1 hour
- **Prefetch multiplier**: 1 (process one task at a time)
- **Result expiration**: Default (1 day)

## Error Handling

### Automatic Retries

Tasks automatically retry on failure with exponential backoff:
- **Max retries**: 3
- **Initial delay**: 60 seconds
- **Backoff**: 60s → 120s → 240s

### Error Types

1. **ValidationError**: Invalid MOD56 schema
2. **ValueError**: Missing required fields or columns
3. **Exception**: General processing errors

All errors are logged with job_id correlation.

## Monitoring

### Celery Events

Start events monitoring:
```bash
celery -A worker.celery_app.app events
```

### Flower (Web UI)

Install and run Flower:
```bash
pip install flower
celery -A worker.celery_app.app flower
```

Access UI at: http://localhost:5555

### Logs

View worker logs:
```bash
celery -A worker.celery_app.app worker -l info
```

Log levels: `debug`, `info`, `warning`, `error`, `critical`

## Testing

Run worker tests:
```bash
pytest tests/test_worker.py -v
```

Test coverage:
```bash
pytest tests/test_worker.py --cov=worker --cov-report=html
```

## Production Deployment

### Systemd Service

Create `/etc/systemd/system/celery-worker.service`:
```ini
[Unit]
Description=Celery Worker for Module A
After=network.target redis.service

[Service]
Type=forking
User=appuser
Group=appuser
WorkingDirectory=/app
Environment="REDIS_URL=redis://redis:6379/0"
ExecStart=/usr/local/bin/celery -A worker.celery_app.app worker --detach --pidfile=/var/run/celery/worker.pid --logfile=/var/log/celery/worker.log --loglevel=info
ExecStop=/bin/kill -s TERM $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
```

Start service:
```bash
sudo systemctl start celery-worker
sudo systemctl enable celery-worker
```

### Docker Compose

Already configured in `.devcontainer/docker-compose.yml`:
```yaml
worker:
  build: .
  depends_on:
    - redis
  command: ["poetry", "run", "celery", "-A", "worker.celery_app.app", "worker", "-l", "info"]
  environment:
    REDIS_URL: redis://redis:6379
```

## Troubleshooting

### Worker won't start

1. **Check Redis connection:**
   ```bash
   redis-cli ping  # Should return "PONG"
   ```

2. **Verify imports:**
   ```bash
   python -c "from worker.celery_app import app; print('OK')"
   ```

3. **Check logs:**
   ```bash
   celery -A worker.celery_app.app worker -l debug
   ```

### Tasks failing

1. **Check task status:**
   ```python
   result = process_mod56_to_mod80.delay(...)
   print(result.traceback)  # View error traceback
   ```

2. **Inspect errors:**
   ```bash
   # View failed tasks
   celery -A worker.celery_app.app inspect failed
   ```

3. **Purge queue:**
   ```bash
   celery -A worker.celery_app.app purge
   ```

### Performance issues

1. **Increase concurrency:**
   ```bash
   celery -A worker.celery_app.app worker --concurrency=8
   ```

2. **Use multiple workers:**
   ```bash
   # Terminal 1
   celery -A worker.celery_app.app worker -n worker1@%h
   
   # Terminal 2
   celery -A worker.celery_app.app worker -n worker2@%h
   ```

3. **Monitor queue length:**
   ```bash
   celery -A worker.celery_app.app inspect active_queues
   ```

## Future Enhancements

### Week 3: Vertex AI Integration
- Replace `_generate_recommendations_placeholder` with real GenAI calls
- Add Vertex AI configuration and credentials
- Implement prompt engineering for product recommendations

### Day 8: Database Integration
- Implement `_store_results` with PostgreSQL
- Add job status tracking
- Store MOD80 output for retrieval

### Future:
- Add priority queues for urgent jobs
- Implement result caching
- Add webhook notifications on completion
- Create admin API for job management

## References

- [Celery Documentation](https://docs.celeryq.dev/)
- [Redis Documentation](https://redis.io/docs/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Module A Architecture](../README.md)
