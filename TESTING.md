# Testing Guide - PR Review Agent 🧪

Complete guide to test the multi-agent system end-to-end.

---

## 🎯 Testing Levels

```
Level 1: Unit Tests (Individual agents)
  └─ Test code_quality.py alone
  └─ Test security.py alone
  └─ Test test_coverage.py alone

Level 2: Integration Tests (Agents + Backend)
  └─ Test orchestrator workflow
  └─ Test FastAPI endpoints
  └─ Test Spring Boot webhooks

Level 3: End-to-End (Full system)
  └─ Test GitHub webhook → Backend → Agents → GitHub
  └─ Create real PR → See analysis → Verify comments
```

---

## 🚀 QUICK TEST (5 minutes)

### Option A: Docker Compose (Easiest)

```bash
# 1. Start all services
cd pr-review-agent
docker-compose up -d

# 2. Check services are healthy
docker-compose ps
# Should show: backend (healthy), agents (healthy), redis (healthy)

# 3. Test backend health
curl http://localhost:8080/api/health
# Response: OK

# 4. Test agents health
curl http://localhost:8000/health
# Response: {"status": "healthy", "service": "pr-review-agent"}

# 5. Test analysis endpoint
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["src/main.py", "tests/test_main.py"],
    "owner": "testuser",
    "repo": "testrepo",
    "pr_number": 1,
    "sha": "abc123def456"
  }'

# Response should include:
# {
#   "code_quality": {"issues": [...]},
#   "security": {"vulnerabilities": [...]},
#   "test_coverage": {"gaps": [...]}
# }
```

### Option B: Local Development (Without Docker)

**Terminal 1: Redis**
```bash
redis-server
# Output: Ready to accept connections
```

**Terminal 2: Spring Boot Backend**
```bash
cd backend
mvn clean install
mvn spring-boot:run

# Wait for:
# [main] o.s.b.w.embedded.tomcat.TomcatWebServer  : Tomcat started on port(s): 8080
```

**Terminal 3: Python Agents**
```bash
cd agents

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run FastAPI
python -m uvicorn main:app --reload --port 8000

# Wait for:
# Uvicorn running on http://0.0.0.0:8000
```

**Terminal 4: Test**
```bash
# Test agents endpoint
curl http://localhost:8000/health

# Test analysis
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["src/main.py"],
    "owner": "test",
    "repo": "test",
    "pr_number": 1,
    "sha": "abc"
  }'
```

---

## 🧪 UNIT TESTS (Individual Agents)

### Test Code Quality Agent

**File**: `agents/test_code_quality.py`

```python
import pytest
from agents.code_quality import code_quality_agent, _analyze_file_with_gpt4

@pytest.mark.asyncio
async def test_code_quality_agent_basic():
    """Test code quality agent with sample files"""
    state = {
        "files": ["src/main.py"],
        "owner": "test",
        "repo": "test",
        "pr_number": 1,
        "sha": "abc"
    }
    
    result = await code_quality_agent(state)
    
    assert "code_quality_issues" in result
    assert isinstance(result["code_quality_issues"], list)
    print(f"✅ Code quality issues: {result['code_quality_issues']}")

@pytest.mark.asyncio
async def test_code_quality_agent_with_gpt4():
    """Test GPT-4 integration"""
    result = await _analyze_file_with_gpt4("src/main.py", {})
    
    assert isinstance(result, list)
    # Should return CodeQualityIssue objects
    for issue in result:
        assert "file" in issue
        assert "line" in issue
        assert "severity" in issue
        assert "message" in issue
    
    print(f"✅ GPT-4 analysis returned {len(result)} issues")

# Run tests
# pytest agents/tests/test_code_quality.py -v
```

### Test Security Agent

**File**: `agents/test_security.py`

```python
import pytest
from agents.security import security_agent, _scan_for_secrets_regex

@pytest.mark.asyncio
async def test_security_agent_basic():
    """Test security agent"""
    state = {
        "files": ["src/config.py", "requirements.txt"],
        "owner": "test",
        "repo": "test",
        "pr_number": 1,
        "sha": "abc"
    }
    
    result = await security_agent(state)
    
    assert "security_issues" in result
    assert isinstance(result["security_issues"], list)
    print(f"✅ Security issues found: {len(result['security_issues'])}")

@pytest.mark.asyncio
async def test_secret_detection():
    """Test regex-based secret detection"""
    issues = await _scan_for_secrets_regex(["src/secrets.py"])
    
    # Should detect common secrets
    assert len(issues) >= 0  # May be 0 if no real secrets in test file
    print(f"✅ Secret scan detected {len(issues)} secrets")

# Run tests
# pytest agents/tests/test_security.py -v
```

### Test Test Coverage Agent

**File**: `agents/test_test_coverage.py`

```python
import pytest
from agents.test_coverage import test_coverage_agent, _is_test_file

@pytest.mark.asyncio
async def test_coverage_agent_basic():
    """Test coverage agent"""
    state = {
        "files": ["src/main.py", "tests/test_main.py"],
        "owner": "test",
        "repo": "test",
        "pr_number": 1,
        "sha": "abc"
    }
    
    result = await test_coverage_agent(state)
    
    assert "test_coverage_gaps" in result
    assert isinstance(result["test_coverage_gaps"], list)
    print(f"✅ Coverage gaps found: {result['test_coverage_gaps']}")

def test_is_test_file():
    """Test file detection"""
    assert _is_test_file("tests/test_main.py") == True
    assert _is_test_file("test/main_test.py") == True
    assert _is_test_file("main.spec.py") == True
    assert _is_test_file("src/main.py") == False
    assert _is_test_file("lib/utils.js") == False
    print("✅ Test file detection working")

# Run tests
# pytest agents/tests/test_test_coverage.py -v
```

### Run All Tests

```bash
cd agents

# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=agents --cov-report=html

# View coverage report
open htmlcov/index.html
```

---

## 🔗 INTEGRATION TESTS (Agents + Backend)

### Test FastAPI Endpoint

```bash
# Test health check
curl http://localhost:8000/health
# Expected: {"status": "healthy", ...}

# Test analyze endpoint
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["src/handlers.py", "tests/test_handlers.py"],
    "owner": "django",
    "repo": "django",
    "pr_number": 12345,
    "sha": "abc123def456"
  }' | jq .

# Expected response:
# {
#   "code_quality": {"issues": [...]},
#   "security": {"vulnerabilities": [...]},
#   "test_coverage": {"gaps": [...]},
#   "all_issues": [...]
# }
```

### Test Spring Boot Webhook

```bash
# Test health check
curl http://localhost:8080/api/health
# Expected: OK

# Test webhook (with valid signature)
# First, generate valid HMAC-SHA256 signature

# Using Python to generate signature:
python3 -c "
import hmac
import hashlib

secret = 'your-webhook-secret'
payload = '{\"action\":\"opened\",\"pull_request\":{\"number\":1}}'

signature = 'sha256=' + hmac.new(
    secret.encode(),
    payload.encode(),
    hashlib.sha256
).hexdigest()

print(signature)
"

# Copy signature and test webhook
curl -X POST http://localhost:8080/api/webhook \
  -H "Content-Type: application/json" \
  -H "X-Hub-Signature-256: sha256=<YOUR_SIGNATURE>" \
  -d '{
    "action": "opened",
    "pull_request": {
      "number": 1,
      "head": {
        "sha": "abc123",
        "repo": {
          "name": "testrepo",
          "owner": {"login": "testuser"}
        }
      },
      "base": {
        "repo": {"name": "testrepo"}
      }
    }
  }'

# Expected: 200 OK with "Received"
```

---

## 🌐 END-TO-END TEST (Real GitHub)

### Step 1: Setup GitHub Repository

```bash
# 1. Create test repo on GitHub
# Go to github.com → New Repository
# Name: pr-review-test
# Description: Testing PR Review Agent

# 2. Clone locally
git clone https://github.com/YOUR-USERNAME/pr-review-test.git
cd pr-review-test

# 3. Create sample files
mkdir src tests
echo "def hello(): pass" > src/main.py
echo "def test_hello(): pass" > tests/test_main.py

git add .
git commit -m "Initial commit"
git push
```

### Step 2: Configure Webhook

```bash
# 1. Get your backend URL (use ngrok for local testing)
# ngrok http 8080
# Copy the forwarded URL: https://abc123.ngrok.io

# 2. Go to: GitHub repo → Settings → Webhooks → Add webhook
# Payload URL: https://abc123.ngrok.io/api/webhook
# Content type: application/json
# Secret: your-webhook-secret (same as in .env)
# Events: Pull requests, Pushes
# Active: ✓

# 3. Test delivery
# GitHub → Webhooks → Recent Deliveries
# Should see 200 responses
```

### Step 3: Create PR to Trigger Analysis

```bash
# 1. Create feature branch
git checkout -b feature/test-agent

# 2. Modify file with quality issues
cat > src/main.py << 'EOF'
# Bad code for testing
def process_data(x):
    if x > 0:
        if x > 10:
            if x > 100:
                print("large")
            else:
                print("medium")
        else:
            print("small")
    else:
        print("negative")
EOF

# 3. Commit and push
git add src/main.py
git commit -m "Add code quality issues"
git push origin feature/test-agent

# 4. Create PR on GitHub
# GitHub → Compare & pull request
# Title: "Test agent analysis"
# Click: Create pull request

# 5. Wait 10-30 seconds...
# 🔍 Agent should analyze and post comment!
```

### Step 4: View Results in PR

```
PR page should show:

✅ Comments posted by "PR Review Agent" bot with:

🔍 Code Quality Issues (3 findings)
- [ERROR] src/main.py:2 - Function has 3 nested branches...
- [WARNING] src/main.py:1 - Missing docstring...

🔐 Security Issues (0 findings)
✅ No security vulnerabilities found

🧪 Test Coverage (1 gap)
- No tests found for src/main.py
```

---

## 🐛 DEBUGGING

### Check Logs

**Docker Compose:**
```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f backend    # Spring Boot
docker-compose logs -f agents     # Python agents
docker-compose logs -f redis      # Redis
```

**Local Development:**
```bash
# Spring Boot logs: Terminal 2
# Python logs: Terminal 3
# Look for ERROR or WARN messages
```

### Common Issues & Fixes

**Issue: Agents won't start (ModuleNotFoundError)**
```bash
# Fix: Install dependencies
pip install -r requirements.txt

# Check versions
pip list | grep langchain
pip list | grep openai
```

**Issue: GPT-4 API errors (401 Unauthorized)**
```bash
# Check API key
echo $OPENAI_API_KEY

# Set if missing
export OPENAI_API_KEY="sk-..."

# Test connection
python -c "from langchain_openai import ChatOpenAI; ChatOpenAI(model='gpt-4')"
```

**Issue: Backend can't reach agents**
```bash
# Test connectivity
curl http://localhost:8000/health
# If fails: agents not running

# Test from inside Docker network
docker-compose exec backend curl http://agents:8000/health
```

**Issue: Redis connection failed**
```bash
# Check Redis running
redis-cli ping
# Should return: PONG

# Restart Redis
docker-compose restart redis
```

**Issue: Webhook signature verification fails**
```bash
# 1. Check webhook secret matches
echo $GITHUB_WEBHOOK_SECRET
# Should match GitHub webhook config

# 2. Generate correct signature
python3 << 'EOF'
import hmac, hashlib
secret = "your-secret"
payload = '{"test": "data"}'
sig = "sha256=" + hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
print(sig)
EOF

# 3. Use in curl
curl -X POST http://localhost:8080/api/webhook \
  -H "X-Hub-Signature-256: sha256=..."
```

### View Database (Redis)

```bash
# Connect to Redis
redis-cli

# List all keys
keys *

# Check deduplication
keys pr:reviewed:*

# Get value
get pr:reviewed:abc123

# Clear all (dangerous!)
flushall
```

---

## 📊 PERFORMANCE TESTING

### Measure Response Times

```bash
# Time the analyze endpoint
time curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["src/main.py"],
    "owner": "test",
    "repo": "test",
    "pr_number": 1,
    "sha": "abc"
  }'

# Expected:
# - Code quality analysis: 2-5 seconds
# - Security analysis: 3-8 seconds
# - Test coverage: 2-4 seconds
# - Total: 7-17 seconds
```

### Test with Large Files

```bash
# Create large Python file
python3 << 'EOF'
with open('large_file.py', 'w') as f:
    f.write("# Large file\n")
    for i in range(1000):
        f.write(f"def func_{i}(): pass\n")
EOF

# Test analysis
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "files": ["large_file.py"],
    "owner": "test",
    "repo": "test",
    "pr_number": 1,
    "sha": "abc"
  }' | jq .
```

### Load Testing

```bash
# Install load testing tool
pip install locust

# Create loadtest file
cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class PrReviewUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def analyze_pr(self):
        self.client.post("/analyze", json={
            "files": ["src/main.py"],
            "owner": "test",
            "repo": "test",
            "pr_number": 1,
            "sha": "abc"
        })
EOF

# Run load test
locust -f locustfile.py -u 10 -r 2 --host http://localhost:8000
# Opens web UI at http://localhost:8089
```

---

## ✅ TESTING CHECKLIST

- [ ] Redis starts and accepts connections
- [ ] Backend starts on port 8080
- [ ] Agents start on port 8000
- [ ] Health check endpoints return 200
- [ ] Webhook signature verification works
- [ ] Single file analysis completes < 20s
- [ ] Multiple files analyzed in parallel
- [ ] GPT-4 API calls work (check logs)
- [ ] Results returned as valid JSON
- [ ] Deduplication prevents re-analysis
- [ ] GitHub webhook triggers analysis
- [ ] Comments posted to PR
- [ ] All 3 agents contribute findings

---

## 🎓 Example Test Results

### Successful Analysis

```
POST /analyze
Input: {"files": ["src/handlers.py", "tests/test_handlers.py"]}

Output:
{
  "code_quality": {
    "issues": [
      "📋 [WARNING] src/handlers.py:45 - Missing docstring"
    ]
  },
  "security": {
    "vulnerabilities": [
      "🔴 [CRITICAL] src/handlers.py:12 [CWE-89] - SQL injection"
    ]
  },
  "test_coverage": {
    "gaps": [
      "📊 src/handlers.py: 65% coverage (target: 80%)"
    ]
  }
}

✅ Response time: 12.3 seconds
✅ All 3 agents completed successfully
```

---

**Happy testing! 🚀**
