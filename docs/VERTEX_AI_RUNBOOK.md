# Vertex AI Operations Runbook

## Quick Reference

**Service:** Vertex AI Integration for Module A  
**Monitoring Dashboard:** [TODO: Add link]  
**Logs:** CloudWatch/Stackdriver [TODO: Add link]  
**On-Call Rotation:** [TODO: Add PagerDuty link]

---

## Common Issues & Solutions

### 1. High Error Rate (> 5%)

**Symptoms:**
- Jobs failing with `VertexAITransientError`
- Circuit breaker frequently opening
- Health check endpoint returning unhealthy

**Diagnostic Steps:**
```bash
# Check recent error logs
grep "VertexAITransientError" /var/log/module-a/worker.log | tail -50

# Check circuit breaker state
curl -H "Authorization: Bearer $TOKEN" \
  https://api.module-a.example.com/api/v1/health/vertex-ai

# Check Vertex AI endpoint status in GCP Console
gcloud ai endpoints describe $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION
```

**Common Causes:**
1. **Vertex AI endpoint is down/updating**
   - Check GCP Console for endpoint status
   - Check for ongoing deployments
   - Action: Wait for deployment to complete or rollback

2. **Network issues**
   - Check VPC connectivity
   - Check firewall rules
   - Action: Verify network configuration

3. **Model deployment failure**
   - Check model deployment logs in GCP
   - Verify model compatibility
   - Action: Rollback to previous model version

**Resolution:**
```bash
# If endpoint is healthy but circuit breaker is open, wait for timeout
# Circuit will automatically reset to half-open after 60s

# If persistent issues, temporarily disable Vertex AI:
# Set VERTEX_AI_ENDPOINT_ID="" to use mock predictions

# Check worker logs for recovery
tail -f /var/log/module-a/worker.log | grep "vertex_ai"
```

---

### 2. Rate Limit Exceeded

**Symptoms:**
- Jobs failing with `TooManyRequestsError`
- Error: "Rate limit exceeded: X/100 requests in last hour"

**Diagnostic Steps:**
```bash
# Check current rate limit status
curl -H "Authorization: Bearer $TOKEN" \
  https://api.module-a.example.com/api/v1/health/vertex-ai | jq '.rate_limiter_requests'

# Check recent job submission rate
psql -c "SELECT DATE_TRUNC('hour', created_at) as hour, COUNT(*) 
         FROM jobs 
         WHERE created_at > NOW() - INTERVAL '24 hours' 
         GROUP BY hour 
         ORDER BY hour DESC;"
```

**Resolution:**
```bash
# Option 1: Increase rate limit (if budget allows)
# Update environment variable:
export VERTEX_AI_MAX_REQUESTS_PER_HOUR=200

# Restart workers:
systemctl restart module-a-worker

# Option 2: Implement request queuing
# Jobs will be processed as rate limit resets

# Option 3: Scale to multiple endpoints (advanced)
# Deploy model to multiple endpoints for load balancing
```

**Prevention:**
- Set appropriate rate limits based on expected load
- Monitor request patterns
- Implement request throttling at API level

---

### 3. Circuit Breaker Stuck Open

**Symptoms:**
- All requests failing immediately
- Error: "Circuit breaker is open"
- Health check shows circuit_breaker_state: "open"

**Diagnostic Steps:**
```bash
# Check circuit breaker state
curl -H "Authorization: Bearer $TOKEN" \
  https://api.module-a.example.com/api/v1/health/vertex-ai

# Check recent failure count
grep "Circuit breaker opened" /var/log/module-a/worker.log | tail -10

# Check if underlying issue is resolved
gcloud ai endpoints predict $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --json-request='{"instances": [{"test": true}]}'
```

**Resolution:**
```bash
# Wait for timeout (default: 60 seconds)
# Circuit will automatically transition to half-open

# If underlying issue persists:
# 1. Check Vertex AI endpoint health
# 2. Verify credentials are valid
# 3. Check network connectivity

# Manual circuit breaker reset (if needed):
# Restart worker process
systemctl restart module-a-worker

# Or adjust circuit breaker settings:
export VERTEX_AI_CIRCUIT_BREAKER_THRESHOLD=10  # More tolerant
export VERTEX_AI_CIRCUIT_BREAKER_TIMEOUT=30    # Faster recovery
systemctl restart module-a-worker
```

---

### 4. Model Version Mismatch

**Symptoms:**
- Warning logs: "Model version mismatch: expected v1.2.3, got v1.2.4"
- Predictions may have different format or quality

**Diagnostic Steps:**
```bash
# Check current deployed model version
gcloud ai endpoints describe $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --format="value(deployedModels[0].model)"

# Check expected version in config
echo $VERTEX_AI_EXPECTED_MODEL_VERSION

# Check recent predictions for errors
psql -c "SELECT job_id, error_message 
         FROM jobs 
         WHERE status = 'failed' 
           AND error_message LIKE '%version%' 
         ORDER BY created_at DESC 
         LIMIT 10;"
```

**Resolution:**
```bash
# Option 1: Update expected version to match deployed version
export VERTEX_AI_EXPECTED_MODEL_VERSION=v1.2.4
systemctl restart module-a-worker

# Option 2: Rollback model deployment (if new version has issues)
gcloud ai endpoints undeploy-model $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --deployed-model-id=$NEW_MODEL_ID

# Redeploy previous version
gcloud ai endpoints deploy-model $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --model=$OLD_MODEL_ID \
  --display-name=production

# Option 3: Accept new version (if working correctly)
# Remove version validation:
export VERTEX_AI_EXPECTED_MODEL_VERSION=""
```

---

### 5. Slow Predictions (> 2s per request)

**Symptoms:**
- Jobs taking longer than expected
- Timeout errors
- High latency in metrics

**Diagnostic Steps:**
```bash
# Check recent prediction latencies
grep "vertex_ai_prediction_complete" /var/log/module-a/worker.log \
  | jq '.duration_ms' | sort -n | tail -10

# Check Vertex AI endpoint metrics in GCP Console
# Look for: Online prediction latency, Request count, Error rate

# Check database query performance
psql -c "SELECT job_id, 
                EXTRACT(EPOCH FROM (completed_at - created_at)) as duration_seconds 
         FROM jobs 
         WHERE status = 'completed' 
           AND completed_at > NOW() - INTERVAL '1 hour' 
         ORDER BY duration_seconds DESC 
         LIMIT 10;"
```

**Resolution:**
```bash
# Option 1: Optimize batch size
# Smaller batches = more requests but lower latency
export VERTEX_AI_BATCH_SIZE=50
systemctl restart module-a-worker

# Option 2: Scale up Vertex AI endpoint
# Increase compute resources in GCP Console
gcloud ai endpoints update $ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --min-replica-count=2 \
  --max-replica-count=10

# Option 3: Enable model caching (if supported)
# Check with ML team for caching options

# Option 4: Parallel processing
# Increase worker concurrency
export CELERY_WORKER_CONCURRENCY=4
systemctl restart module-a-worker
```

---

### 6. Prediction Validation Errors

**Symptoms:**
- Jobs completing but with fallback values
- Error logs: "Invalid prediction format for product X"
- Low confidence scores (0.0)

**Diagnostic Steps:**
```bash
# Check recent validation errors
grep "Invalid prediction" /var/log/module-a/worker.log | tail -20

# Check raw prediction format
psql -c "SELECT input_data, result_data 
         FROM jobs 
         WHERE result_data LIKE '%\"error\":%' 
         ORDER BY created_at DESC 
         LIMIT 5;"

# Test prediction format directly
python3 << EOF
from app.services.vertex_ai_models import parse_vertex_prediction

# Test with sample prediction
prediction = {"optimization_score": 0.8, "audience_type": 1, "platform_scores": {}, "confidence": 0.7}
try:
    result = parse_vertex_prediction(prediction, "test-product")
    print("Valid:", result)
except Exception as e:
    print("Invalid:", e)
EOF
```

**Resolution:**
```bash
# Option 1: Update prediction parser
# If model output format changed, update vertex_ai_models.py
# Example: Add support for new field format

# Option 2: Retrain/redeploy model
# Contact ML team to fix model output format

# Option 3: Use fallback gracefully
# Current behavior: logs error, uses defaults
# Decide if this is acceptable or needs alerting

# Option 4: Add format conversion layer
# Create adapter to transform model output to expected format
```

---

### 7. Cost Overrun

**Symptoms:**
- GCP billing alert triggered
- Daily spend exceeds `VERTEX_AI_MAX_COST_PER_DAY`
- Unexpected high request volume

**Diagnostic Steps:**
```bash
# Check daily request volume
psql -c "SELECT DATE(created_at) as date, 
                COUNT(*) as jobs, 
                COUNT(*) * 0.01 as estimated_cost_usd 
         FROM jobs 
         WHERE created_at > NOW() - INTERVAL '7 days' 
         GROUP BY DATE(created_at) 
         ORDER BY date DESC;"

# Check GCP Billing dashboard
# Navigate to: GCP Console > Billing > Cost Table
# Filter by: Service = Vertex AI

# Check for unusual request patterns
psql -c "SELECT user_id, COUNT(*) as job_count 
         FROM jobs 
         WHERE created_at > NOW() - INTERVAL '24 hours' 
         GROUP BY user_id 
         ORDER BY job_count DESC 
         LIMIT 10;"
```

**Resolution:**
```bash
# Emergency: Temporarily disable Vertex AI
export VERTEX_AI_ENDPOINT_ID=""
systemctl restart module-a-worker
# This will use mock predictions until re-enabled

# Implement stricter rate limits
export VERTEX_AI_MAX_REQUESTS_PER_HOUR=50
systemctl restart module-a-worker

# Add per-user quotas (code change required)
# TODO: Implement user-level rate limiting

# Optimize batch processing
# Increase batch size to reduce API calls
export VERTEX_AI_BATCH_SIZE=200
export VERTEX_AI_MAX_INSTANCES_PER_REQUEST=200
systemctl restart module-a-worker

# Set up cost alerts
gcloud billing budgets create \
  --billing-account=$BILLING_ACCOUNT \
  --display-name="Vertex AI Daily Budget" \
  --budget-amount=50 \
  --threshold-rule=percent=50,basis=current-spend \
  --threshold-rule=percent=90,basis=current-spend \
  --threshold-rule=percent=100,basis=current-spend
```

---

### 8. Database Connection Issues

**Symptoms:**
- Jobs not being created or updated
- Database connection errors in logs
- Workers unable to store results

**Diagnostic Steps:**
```bash
# Check database connectivity
psql -h $DB_HOST -U $DB_USER -d $DB_NAME -c "SELECT 1;"

# Check connection pool status
# Look for: connection pool exhausted, too many connections

# Check job table for stuck jobs
psql -c "SELECT status, COUNT(*) 
         FROM jobs 
         WHERE created_at > NOW() - INTERVAL '24 hours' 
         GROUP BY status;"

# Check for long-running queries
psql -c "SELECT pid, now() - query_start as duration, query 
         FROM pg_stat_activity 
         WHERE state != 'idle' 
         ORDER BY duration DESC 
         LIMIT 10;"
```

**Resolution:**
```bash
# Restart database (if possible)
systemctl restart postgresql

# Increase connection pool size
export DB_POOL_SIZE=20
export DB_MAX_OVERFLOW=10
systemctl restart module-a-worker

# Kill stuck queries
psql -c "SELECT pg_terminate_backend(pid) 
         FROM pg_stat_activity 
         WHERE state != 'idle' 
           AND now() - query_start > INTERVAL '10 minutes';"

# Check for missing indexes
psql -c "SELECT schemaname, tablename, indexname 
         FROM pg_indexes 
         WHERE tablename = 'jobs';"
```

---

## Monitoring & Alerts

### Key Metrics to Monitor

1. **Request Rate**
   - Metric: `vertex_ai_requests_per_hour`
   - Alert: > 90% of `VERTEX_AI_MAX_REQUESTS_PER_HOUR`

2. **Error Rate**
   - Metric: `vertex_ai_error_rate`
   - Alert: > 5% errors

3. **Prediction Latency**
   - Metric: `vertex_ai_prediction_duration_ms`
   - Alert: p95 > 2000ms

4. **Circuit Breaker State**
   - Metric: `circuit_breaker_state`
   - Alert: State = "open" for > 5 minutes

5. **Job Processing Time**
   - Metric: `job_processing_duration_seconds`
   - Alert: p95 > 60 seconds

6. **Daily Cost**
   - Metric: GCP Billing API
   - Alert: > `VERTEX_AI_MAX_COST_PER_DAY`

### Setting Up Alerts

```bash
# Example: CloudWatch Alarm (AWS)
aws cloudwatch put-metric-alarm \
  --alarm-name vertex-ai-high-error-rate \
  --alarm-description "Vertex AI error rate > 5%" \
  --metric-name ErrorRate \
  --namespace ModuleA/VertexAI \
  --statistic Average \
  --period 300 \
  --threshold 5.0 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

# Example: GCP Monitoring Alert
gcloud alpha monitoring policies create \
  --notification-channels=$CHANNEL_ID \
  --display-name="Vertex AI High Error Rate" \
  --condition-threshold-value=5.0 \
  --condition-threshold-duration=300s \
  --condition-threshold-filter='resource.type="vertex_ai_endpoint"'
```

---

## Maintenance Procedures

### Deploying New Model Version

```bash
# 1. Deploy model to staging endpoint first
gcloud ai endpoints deploy-model $STAGING_ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --model=$NEW_MODEL_ID \
  --display-name=staging-test

# 2. Test predictions on staging
curl -X POST https://staging-api.example.com/api/v1/jobs/mod80/submit \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d @test_payload.json

# 3. Verify results
curl https://staging-api.example.com/api/v1/jobs/$JOB_ID/status \
  -H "Authorization: Bearer $TOKEN"

# 4. Deploy to production with traffic split (canary)
gcloud ai endpoints deploy-model $PROD_ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --model=$NEW_MODEL_ID \
  --display-name=production-v2 \
  --traffic-split=OLD_MODEL_ID=90,NEW_MODEL_ID=10

# 5. Monitor metrics for 1-2 hours
# Check error rate, latency, prediction quality

# 6. Gradually increase traffic to new model
gcloud ai endpoints update-traffic-split $PROD_ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --traffic-split=OLD_MODEL_ID=50,NEW_MODEL_ID=50

# 7. Full cutover after validation
gcloud ai endpoints update-traffic-split $PROD_ENDPOINT_ID \
  --project=$PROJECT_ID \
  --region=$REGION \
  --traffic-split=NEW_MODEL_ID=100

# 8. Update expected version in config
export VERTEX_AI_EXPECTED_MODEL_VERSION=v1.2.4
systemctl restart module-a-worker
```

### Updating Configuration

```bash
# 1. Update environment variables
vi /etc/module-a/config.env

# 2. Restart workers (graceful)
systemctl reload module-a-worker

# 3. Verify new config loaded
curl -H "Authorization: Bearer $TOKEN" \
  https://api.example.com/api/v1/health/vertex-ai
```

### Scaling Workers

```bash
# Increase worker count
systemctl start module-a-worker@2
systemctl start module-a-worker@3

# Or scale via orchestration (Kubernetes, ECS, etc.)
kubectl scale deployment module-a-worker --replicas=5
```

---

## Emergency Contacts

| Role | Name | Contact |
|------|------|---------|
| Tech Lead | Abel | abel@example.com |
| ML Engineer | [Name] | ml-team@example.com |
| DevOps | [Name] | devops@example.com |
| On-Call | Rotation | pagerduty.example.com |

---

## Related Links

- [Architecture Documentation](./VERTEX_AI_ARCHITECTURE.md)
- [Security Documentation](./SECURITY.md)
- [GCP Vertex AI Console](https://console.cloud.google.com/vertex-ai/)
- [Monitoring Dashboard](TODO)
- [Incident Response Playbook](TODO)
