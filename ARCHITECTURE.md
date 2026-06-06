# Architecture & Configuration Guide

## System Architecture

```
GitHub PR Event
       ↓
┌─────────────────────────┐
│  WebhookController      │  ← Receives & verifies GitHub webhook
│  (Spring Boot 8080)     │
└────────────┬────────────┘
             ↓
┌─────────────────────────┐
│ AgentOrchestrationService│  ← Calls Python agents, aggregates results
└────────────┬────────────┘
             ↓
┌─────────────────────────┐
│  FastAPI Agents (8000)  │  ← Runs analysis via LangGraph orchestrator
│  ├─ code_quality.py     │
│  ├─ security.py         │
│  └─ test_coverage.py    │
└────────────┬────────────┘
             ↓
┌─────────────────────────┐
│  Redis (6379)           │  ← Deduplication & caching
└─────────────────────────┘
             ↓
         GitHub API
    (Post findings/review)
```

## Configuration Files

### Backend (Spring Boot)

**application.yml**
```yaml
spring.redis.host: REDIS_HOST env var
spring.redis.port: REDIS_PORT env var
github.token: GITHUB_TOKEN env var
github.webhook.secret: GITHUB_WEBHOOK_SECRET env var
agent.server.url: AGENT_SERVER_URL env var
```

**pom.xml**
- Spring Boot 3.1.5
- Java 17
- Redis/Jedis
- Jackson for JSON
- Commons Codec for HMAC

### Agents (Python)

**requirements.txt**
- fastapi & uvicorn: Web framework
- langgraph & langchain: Agent orchestration
- pydantic: Data validation
- pylint, bandit, safety: Code analysis tools

**main.py**
- FastAPI server on port 8000
- `/analyze` endpoint for PR analysis
- `/health` for liveness check

**orchestrator.py**
- LangGraph state machine
- Parallel agent execution
- Result aggregation

## Network Communication

### Docker Network (`pr-review-network`)

| Service | Host:Port | Access |
|---------|-----------|--------|
| Backend | backend:8080 | Internal: `http://backend:8080` |
| Agents | agents:8000 | Internal: `http://agents:8000` |
| Redis | redis:6379 | Internal: `redis://redis:6379` |

### Port Mappings (Host → Container)

| Service | Host Port | Container Port |
|---------|-----------|-----------------|
| Backend | 8080 | 8080 |
| Agents | 8000 | 8000 |
| Redis | 6379 | 6379 |

## GitHub Webhook Flow

1. **Event Trigger**: PR opened/synchronized
2. **Payload Sent**: GitHub → Backend:8080/api/webhook
3. **Signature Verify**: HMAC-SHA256 validation
4. **Agent Call**: Backend calls Agents:8000/analyze
5. **Analysis**: LangGraph orchestrates 3 agents
6. **GitHub API**: Results posted back to PR
7. **Dedup Check**: SHA stored in Redis (7-day TTL)

## Performance Considerations

### Deduplication

- **Key**: `pr:reviewed:{sha}` in Redis
- **TTL**: 7 days (configurable in DeduplicationService.java)
- **Benefit**: Skip re-analysis of same commit

### Parallel Processing

- Code quality, security, test coverage agents run in sequence via LangGraph
- Within each agent, multiple file checks can run in parallel
- Results aggregated before returning to backend

### Caching Opportunities

- GitHub PR metadata (could be cached 1 hour)
- File content (cached by GitHub)
- Agent results (optionally stored in Redis)

## Debugging Checklist

### Services Won't Start

```bash
# 1. Check Docker resources
docker stats

# 2. Review logs
docker-compose logs backend
docker-compose logs agents
docker-compose logs redis

# 3. Check ports not in use
netstat -an | grep 8080
netstat -an | grep 8000
```

### Backend Can't Reach Agents

```bash
# 1. Check network connectivity
docker-compose exec backend curl http://agents:8000/health

# 2. Check DNS resolution
docker-compose exec backend nslookup agents

# 3. Verify service is up
docker-compose ps
```

### Redis Connection Issues

```bash
# 1. Check Redis is running
docker-compose ps redis

# 2. Test connection
docker-compose exec redis redis-cli ping

# 3. Check memory
docker-compose exec redis redis-cli INFO memory
```

### Agent Analysis Not Running

```bash
# 1. Check agent logs
docker-compose logs agents

# 2. Test agent endpoint
curl http://localhost:8000/health
curl -X POST http://localhost:8000/analyze -d '...'

# 3. Check Python dependencies
docker-compose exec agents pip list

# 4. Verify orchestrator imports
docker-compose exec agents python -c "from orchestrator import run_review_workflow; print('OK')"
```

### GitHub Webhook Not Triggering

```bash
# 1. Check webhook delivery
GitHub Settings → Webhooks → Recent Deliveries

# 2. Verify signature secret
# Make sure GITHUB_WEBHOOK_SECRET matches GitHub webhook config

# 3. Check backend logs
docker-compose logs backend | grep -i webhook

# 4. Test locally
curl -X POST http://localhost:8080/api/webhook \
  -H "Content-Type: application/json" \
  -H "X-Hub-Signature-256: sha256=test" \
  -d '{"action":"opened","pull_request":{"number":1}}'
```

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `GITHUB_TOKEN` | (required) | GitHub API token with repo access |
| `GITHUB_WEBHOOK_SECRET` | (required) | Webhook signature secret |
| `REDIS_HOST` | localhost | Redis hostname |
| `REDIS_PORT` | 6379 | Redis port |
| `REDIS_PASSWORD` | (empty) | Redis password if auth required |
| `AGENT_SERVER_URL` | http://localhost:8000 | Agent service URL |
| `SERVER_PORT` | 8080 | Backend server port |
| `LOG_LEVEL` | INFO | Logging level |

## Scaling Considerations

### Horizontal Scaling

- **Backend**: Stateless, can run multiple instances behind LB
  - All call same Redis for dedup
  - All call same agent service

- **Agents**: Independent analysis, can run multiple instances
  - Each instance has full LangGraph orchestrator
  - Consider rate limiting if calling external APIs

- **Redis**: Single instance or cluster
  - Consider Redis Cluster for HA
  - Monitor memory usage

### Vertical Scaling

- **Backend**: Increase JVM heap if needed (`-Xmx2g`)
- **Agents**: Python workers via Gunicorn
  - `gunicorn -w 4 main:app` (multi-worker mode)
- **Redis**: Increase maxmemory and eviction policy

## Security Best Practices

✅ **Webhook Signature Verification**: HMAC-SHA256  
✅ **GitHub Token**: Should have minimal required scopes  
✅ **Secret Management**: Use .env files (git-ignored)  
✅ **Network Isolation**: Use Docker networks  
✅ **Audit Logging**: All webhook events logged  
✅ **Rate Limiting**: Consider adding per-repo limits  

## Monitoring & Observability

### Metrics to Track

- Webhook events received/processed
- Analysis time per PR
- Dedup cache hit rate
- Agent response times
- GitHub API rate limits

### Logs

- Backend: Spring Boot logs in `/api/...`
- Agents: FastAPI logs on stdout
- All operations include PR context (owner/repo/number)

## Extending the System

### Adding a New Agent

1. Create `agents/agents/new_agent.py`
2. Implement async function accepting state
3. Add to `orchestrator.py` workflow graph
4. Update `aggregate_findings()` to merge results

### Adding Language Support

1. Extend language-specific checks in agents
2. Update file pattern matching
3. Add linting/testing tool integrations
4. Add test coverage estimation

### Custom Analysis Rules

1. Edit agent implementations
2. Configure thresholds in application.yml
3. Override default rules via config

---

For more help, check the main [README.md](README.md) or [QUICKSTART.md](QUICKSTART.md)
