# PR Review Agent 🚀

A multi-agent system for automated GitHub PR review using Spring Boot backend and Python LangGraph agents.

## Architecture

```
pr-review-agent/
├── backend/                    ← Spring Boot (Java)
│   ├── src/main/java/
│   │   ├── controller/
│   │   │   └── WebhookController.java
│   │   ├── service/
│   │   │   ├── GitHubService.java
│   │   │   ├── AgentOrchestrationService.java
│   │   │   └── DeduplicationService.java
│   │   └── config/
│   │       └── RedisConfig.java
│   ├── src/main/resources/
│   │   └── application.yml
│   ├── pom.xml
│   └── Dockerfile
│
├── agents/                     ← Python (LangGraph)
│   ├── orchestrator.py         ← builds and runs the state graph
│   ├── agents/
│   │   ├── code_quality.py     ← analyzes code style & complexity
│   │   ├── security.py         ← scans for vulnerabilities
│   │   └── test_coverage.py    ← checks test coverage
│   ├── main.py                 ← FastAPI server
│   ├── requirements.txt
│   └── Dockerfile
│
├── docker-compose.yml          ← Redis + both services
└── README.md
```

## Components

### Backend (Spring Boot)

**WebhookController**: Receives GitHub PR webhooks, verifies signatures, triggers reviews

**GitHubService**: Handles GitHub API interactions (fetch PR data, post reviews, comments)

**AgentOrchestrationService**: Calls Python agents, aggregates results, posts findings to GitHub

**DeduplicationService**: Redis-backed deduplication to prevent re-reviewing same commits

**RedisConfig**: Spring Redis template configuration

### Agents (Python)

**orchestrator.py**: LangGraph state machine orchestrating multi-agent workflow

**code_quality.py**: Analyzes code complexity, style violations, dead code, documentation

**security.py**: Scans for secrets, CVEs, SQL injection, auth issues, insecure crypto

**test_coverage.py**: Checks test coverage, missing tests, untested code paths

**main.py**: FastAPI server exposing `/analyze` endpoint for backend to call

## Setup

### Prerequisites

- Java 17+
- Python 3.11+
- Docker & Docker Compose
- GitHub token with repo access

### 1. Environment Variables

Create `.env` file in root:

```env
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxx
GITHUB_WEBHOOK_SECRET=your-webhook-secret
AGENT_SERVER_URL=http://agents:8000
```

### 2. Build & Run

#### Option A: Docker Compose (Recommended)

```bash
docker-compose up -d
```

Services will start on:
- Backend: http://localhost:8080
- Agents: http://localhost:8000
- Redis: localhost:6379

#### Option B: Local Development

**Backend**:
```bash
cd backend
mvn clean install
mvn spring-boot:run
```

**Agents**:
```bash
cd agents
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

**Redis**:
```bash
redis-server
```

## Usage

### 1. GitHub Webhook Setup

1. Go to repository Settings → Webhooks → Add Webhook
2. Payload URL: `https://your-domain.com/api/webhook`
3. Content type: `application/json`
4. Secret: (use same as `GITHUB_WEBHOOK_SECRET`)
5. Events: Select "Pull requests" and "Push"
6. Check "Active"

### 2. Triggering Reviews

Open a PR → Agent automatically triggers on `opened` or `synchronize` events

### 3. API Endpoints

**Backend**:
```
POST /api/webhook           → GitHub webhook receiver
```

**Agents**:
```
POST /analyze               → Trigger PR analysis
GET  /health               → Health check
GET  /                     → API documentation
```

### 4. Example Analysis Request

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["src/main.py", "tests/test_main.py"],
    "owner": "username",
    "repo": "reponame",
    "pr_number": 42,
    "sha": "abc123def456"
  }'
```

**Response**:
```json
{
  "code_quality": {
    "issues": [
      "[WARNING] src/main.py:45 - Function definitions should have docstrings"
    ]
  },
  "security": {
    "vulnerabilities": [
      "[SECURITY] src/db.py:12 - CWE-798: Potential API key found in code"
    ]
  },
  "test_coverage": {
    "gaps": [
      "[TEST COVERAGE] src/utils.py: 65% coverage (target: 80%)"
    ]
  },
  "all_issues": [...]
}
```

## Features

✅ **Multi-Agent Analysis**: Code quality, security, test coverage  
✅ **GitHub Integration**: Webhook receiver, PR comments, review verdicts  
✅ **Deduplication**: Redis-backed tracking to avoid re-analyzing same commits  
✅ **LangGraph Orchestration**: Deterministic state machine for agent coordination  
✅ **Containerized**: Docker Compose for easy deployment  
✅ **Production Ready**: Error handling, logging, health checks  

## Development

### Adding New Agents

1. Create `agents/agents/new_agent.py`:
```python
async def new_agent(state) -> dict:
    # Process state
    return {"agent_findings": [...]}
```

2. Add node to `orchestrator.py`:
```python
workflow.add_node("new_agent", new_agent)
workflow.add_edge("previous_agent", "new_agent")
```

3. Update aggregation in `aggregate_findings()`

### Testing

Run tests:
```bash
cd agents
pytest tests/ -v --cov=agents
```

## Monitoring

### Logs

```bash
# Docker
docker-compose logs -f backend
docker-compose logs -f agents

# Local
# Check application.yml for log levels
```

### Health Checks

```bash
curl http://localhost:8080/api/health
curl http://localhost:8000/health
```

## Performance

- **Deduplication**: Prevents redundant analysis via SHA tracking
- **Parallel Agents**: LangGraph executes agents in parallel when possible
- **Caching**: Redis stores review results and configuration
- **Fast Response**: Webhook returns 200 immediately, analysis runs async

## Security

🔒 **GitHub Webhook Signature Verification**  
🔒 **Secrets Scanning**: Detects hard-coded credentials  
🔒 **CVE Scanning**: Checks dependencies for known vulnerabilities  
🔒 **HMAC-SHA256**: Webhook payload validation  

## Troubleshooting

### Backend can't reach agents
```bash
# Check network
docker network ls
docker inspect pr-review-agent_pr-review-network

# Verify service discovery
docker-compose exec backend curl http://agents:8000/health
```

### Redis connection failed
```bash
# Restart Redis
docker-compose restart redis

# Check Redis
docker-compose exec redis redis-cli ping
```

### Analysis taking too long
- Check agent logs for errors
- Monitor Redis memory: `MEMORY STATS`
- Consider parallelizing large file sets

## Contributing

1. Create feature branch: `git checkout -b feature/my-agent`
2. Add tests: `pytest tests/test_my_agent.py`
3. Format code: `black agents/`
4. Submit PR

## License

MIT

## Support

Issues? Check:
- Docker logs: `docker-compose logs`
- GitHub webhook deliveries
- Backend application.yml configuration
- Redis connectivity

---

**Happy automated PR reviewing! 🎉**
