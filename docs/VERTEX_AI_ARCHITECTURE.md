# Vertex AI Integration Architecture

## Overview

Module A integrates with Google Cloud Vertex AI to provide AI-powered content optimization recommendations. This document describes the architecture, data flow, and key components.

## System Architecture

```
┌─────────────┐
│   Client    │
│  (HTTP/API) │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│         FastAPI Application         │
│  ┌──────────────────────────────┐  │
│  │  Authentication (JWT)        │  │
│  │  /api/v1/jobs/mod80/submit   │  │
│  │  /api/v1/health/vertex-ai    │  │
│  └──────────────────────────────┘  │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│      PostgreSQL Database             │
│  ┌────────────────────────────────┐ │
│  │  Job Table (job_id, status,   │ │
│  │  input_data, result_data)     │ │
│  └────────────────────────────────┘ │
└──────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│      Redis / Celery Queue            │
│  ┌────────────────────────────────┐ │
│  │  Async Job Queue               │ │
│  │  - process_mod56_to_mod80      │ │
│  │  - check_vertex_ai_health      │ │
│  └────────────────────────────────┘ │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│       Celery Worker                  │
│  ┌────────────────────────────────┐ │
│  │  Data Pipeline                 │ │
│  │  - Extract (MOD56)             │ │
│  │  - Transform (Features)        │ │
│  │  - Load (Predictions)          │ │
│  └────────────┬───────────────────┘ │
└────────────────┼─────────────────────┘
                 │
                 ▼
┌──────────────────────────────────────┐
│    Vertex AI Service (wrapper)       │
│  ┌────────────────────────────────┐ │
│  │  Rate Limiter                  │ │
│  │  Circuit Breaker               │ │
│  │  Metrics Collection            │ │
│  │  Model Version Validation      │ │
│  └────────────┬───────────────────┘ │
└────────────────┼─────────────────────┘
                 │
                 ▼
┌──────────────────────────────────────┐
│  Google Cloud Vertex AI              │
│  ┌────────────────────────────────┐ │
│  │  ML Model Endpoint             │ │
│  │  - Product Optimization Model  │ │
│  │  - Audience Prediction         │ │
│  │  - Platform Recommendations    │ │
│  └────────────────────────────────┘ │
└──────────────────────────────────────┘
```

## Data Flow

### 1. Job Submission (Synchronous)
```
POST /api/v1/jobs/mod80/submit
├── Validate JWT token
├── Validate MOD56 input schema
├── Create job record in database
├── Queue Celery task (async)
└── Return 202 Accepted with job_id
```

### 2. Job Processing (Asynchronous)
```
Celery Worker: process_mod56_to_mod80
├── Fetch job from database
├── Extract features from MOD56 data
│   └── JSONProcessor.process_mod56_json()
├── Prepare prediction instances
├── Call Vertex AI (with protections)
│   ├── Rate Limiter: Check quota
│   ├── Circuit Breaker: Check endpoint health
│   ├── Batch Processing: Split large requests
│   ├── Vertex AI API call
│   ├── Validate model version
│   └── Record metrics
├── Parse and validate predictions
│   └── VertexAIPrediction model (Pydantic)
├── Format MOD80 output
├── Update job record (COMPLETED/FAILED)
└── Store results in database
```

### 3. Result Retrieval
```
GET /api/v1/jobs/{job_id}/status
├── Validate JWT token
├── Check job ownership
├── Return job status + results (if complete)
└── Return error details (if failed)
```

## Key Components

### VertexAIService
**Location:** `app/services/vertex_ai.py`

**Responsibilities:**
- Secure credential management (ADC or service account)
- API call wrapping with error handling
- Model version validation
- Health checks

**Key Features:**
- Rate limiting (default: 100 requests/hour)
- Circuit breaker (5 failures → open for 60s)
- Structured metrics logging
- Retry on transient errors
- Fail fast on client errors

### VertexAIRateLimiter
**Purpose:** Prevent API quota exhaustion and cost overruns

**Behavior:**
- Tracks requests in sliding 1-hour window
- Raises `TooManyRequestsError` when limit exceeded
- Configurable via `VERTEX_AI_MAX_REQUESTS_PER_HOUR`

### CircuitBreaker
**Purpose:** Prevent cascading failures and reduce load on failing endpoints

**States:**
- `CLOSED`: Normal operation, requests allowed
- `OPEN`: Endpoint failing, reject requests immediately
- `HALF_OPEN`: Testing recovery, allow single request

**Behavior:**
- Opens after N consecutive failures (default: 5)
- Remains open for timeout period (default: 60s)
- Attempts recovery via half-open state

### Prediction Validation
**Location:** `app/services/vertex_ai_models.py`

**Input Formats Supported:**
1. Dictionary (preferred):
   ```json
   {
     "optimization_score": 0.85,
     "audience_type": 1,
     "platform_scores": {"Instagram": 0.9, "Facebook": 0.7},
     "confidence": 0.82
   }
   ```

2. List/Tuple (legacy):
   ```json
   [0.85, 1, {"Instagram": 0.9}, 0.82]
   ```

**Validation Rules:**
- `optimization_score`: 0.0 ≤ score ≤ 1.0
- `audience_type`: 0 ≤ type ≤ 5
- `platform_scores`: all scores between 0.0 and 1.0
- `confidence`: 0.0 ≤ confidence ≤ 1.0

### Batch Processing
**Purpose:** Handle large product lists efficiently

**Implementation:**
```python
def _batch_predict(vertex_ai, endpoint_id, instances, batch_size=100):
    # Split instances into batches
    # Process each batch sequentially
    # Combine results
```

**Configuration:**
- `VERTEX_AI_BATCH_SIZE`: Default 100 instances/batch
- `VERTEX_AI_MAX_INSTANCES_PER_REQUEST`: Hard limit

## Security Features

### 1. Credential Management
- **Production:** Use Application Default Credentials (ADC)
- **Development:** Service account JSON via Secret Manager
- **Never:** Hardcode credentials or commit to Git

### 2. Rate Limiting
- Per-hour request quotas
- Cost controls via `VERTEX_AI_MAX_COST_PER_DAY`
- Per-request instance limits

### 3. Authentication
- All API endpoints require JWT bearer token
- Job ownership validation
- User-scoped job listings

### 4. Error Handling
- Transient errors → Automatic retry (3 attempts)
- Client errors → Fail fast, no retry
- Unknown errors → Logged with context

## Monitoring & Observability

### Metrics Collected
```python
{
  "endpoint_id": "projects/.../endpoints/...",
  "status": "success",
  "duration_ms": 234.56,
  "instance_count": 10,
  "prediction_count": 10,
  "error_type": null,
  "model_version": "v1.2.3",
  "retry_count": 0,
  "timestamp": "2025-11-13T10:30:00Z"
}
```

### Health Checks
- **Endpoint:** `GET /api/v1/health/vertex-ai`
- **Frequency:** Every 5 minutes (periodic task)
- **Response:**
  ```json
  {
    "healthy": true,
    "endpoint_id": "...",
    "model_version": "v1.2.3",
    "circuit_breaker_state": "closed",
    "rate_limiter_requests": 15
  }
  ```

### Logging
- Structured JSON logging
- Log levels: INFO (success), WARNING (degraded), ERROR (failure)
- Contextual fields for filtering and alerting

## Configuration

### Required Environment Variables
```bash
# GCP Configuration
GCP_PROJECT_ID=your-project-id
GCP_LOCATION=us-central1
VERTEX_AI_ENDPOINT_ID=projects/.../endpoints/...

# Optional: Service Account (use ADC in production)
GCP_CREDENTIALS_PATH=/path/to/service-account.json

# Rate Limiting & Cost Controls
VERTEX_AI_MAX_REQUESTS_PER_HOUR=100
VERTEX_AI_MAX_COST_PER_DAY=50.0
VERTEX_AI_MAX_INSTANCES_PER_REQUEST=100
VERTEX_AI_BATCH_SIZE=100

# Circuit Breaker
VERTEX_AI_CIRCUIT_BREAKER_THRESHOLD=5
VERTEX_AI_CIRCUIT_BREAKER_TIMEOUT=60

# Model Versioning
VERTEX_AI_EXPECTED_MODEL_VERSION=v1.2.3
VERTEX_AI_MIN_MODEL_VERSION=v1.0.0
```

## Error Scenarios & Recovery

### Scenario 1: Rate Limit Exceeded
**Error:** `TooManyRequestsError`
**Behavior:** Request rejected immediately
**Recovery:** Wait for window to reset (1 hour)
**Mitigation:** Increase `VERTEX_AI_MAX_REQUESTS_PER_HOUR` or implement request queuing

### Scenario 2: Endpoint Unavailable
**Error:** `VertexAITransientError` (ServiceUnavailable)
**Behavior:** Celery auto-retry (3 attempts, 60s delay)
**Recovery:** Endpoint recovers, request succeeds
**Mitigation:** Circuit breaker prevents excessive retries

### Scenario 3: Circuit Breaker Open
**Error:** `VertexAITransientError` ("Circuit breaker is open")
**Behavior:** Requests fail immediately for 60 seconds
**Recovery:** Circuit enters half-open, single test request
**Mitigation:** Monitor health checks, investigate root cause

### Scenario 4: Invalid Prediction Format
**Error:** `ValueError` (validation failure)
**Behavior:** Use fallback values, log error
**Recovery:** Manual investigation of model output
**Mitigation:** Update model or parser to match format

### Scenario 5: Model Version Mismatch
**Error:** Warning logged (not blocking)
**Behavior:** Continue with prediction, log mismatch
**Recovery:** Update `VERTEX_AI_EXPECTED_MODEL_VERSION` or investigate deployment
**Mitigation:** Automated alerts on version changes

## Performance Characteristics

### Latency
- **API Response (job submission):** < 100ms (synchronous)
- **Vertex AI Prediction:** 200-500ms per batch (async)
- **Full Job Processing:** 1-10 seconds (depends on batch count)

### Throughput
- **Max Jobs/Hour:** Limited by `VERTEX_AI_MAX_REQUESTS_PER_HOUR`
- **Max Instances/Job:** Limited by `VERTEX_AI_MAX_INSTANCES_PER_REQUEST`
- **Concurrent Workers:** Configurable (default: 1-4)

### Cost Estimation
- **Vertex AI:** ~$0.01-0.10 per 1000 predictions (varies by model)
- **Redis:** Minimal ($0.05/GB-month)
- **PostgreSQL:** Depends on instance size
- **Daily Budget:** Configurable via `VERTEX_AI_MAX_COST_PER_DAY`

## Testing Strategy

### Unit Tests
- Mock Vertex AI responses
- Test rate limiter logic
- Test circuit breaker states
- Test prediction validation

### Integration Tests
- Use staging Vertex AI endpoint
- Test real API calls
- Verify error handling
- Validate end-to-end flow

### Load Tests
- Simulate high request volume
- Verify rate limiting behavior
- Test concurrent job processing
- Monitor resource usage

## Deployment Checklist

- [ ] Configure GCP Project ID
- [ ] Deploy Vertex AI model endpoint
- [ ] Set up Application Default Credentials
- [ ] Configure environment variables
- [ ] Set up monitoring/alerting
- [ ] Run integration tests on staging
- [ ] Configure rate limits appropriately
- [ ] Document on-call procedures
- [ ] Set up cost alerts in GCP
- [ ] Create runbook for common issues

## Related Documentation

- [Security Documentation](./SECURITY.md)
- [Vertex AI Runbook](./VERTEX_AI_RUNBOOK.md) (TODO)
- [API Documentation](../README.md)
- [Worker README](../worker/README.md)
