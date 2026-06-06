# Multi-Agent System - Code Explained 🤖

Complete breakdown of how each agent works with GPT-4 integration.

---

## 📊 System Overview

```
GitHub PR
    ↓
Spring Boot Backend (Java)
    ↓ Calls
FastAPI (Python)
    ↓
LangGraph Orchestrator
    ├─→ 🔍 Code Quality Agent (GPT-4)
    ├─→ 🔐 Security Agent (GPT-4)
    └─→ 🧪 Test Coverage Agent (GPT-4)
    ↓ Aggregates Results
Spring Boot → GitHub API
    ↓
Posts findings as PR comment
```

---

## 🔍 AGENT 1: CODE QUALITY ANALYZER

**File**: `agents/code_quality.py`

### What It Does

Analyzes code for quality issues:
- **Complexity**: Functions > 50 lines, too many branches (cyclomatic complexity)
- **Style**: Variable naming, formatting consistency, code organization
- **Patterns**: Code smells, DRY violations, anti-patterns
- **Documentation**: Missing docstrings, unclear variable names
- **Performance**: N+1 queries, inefficient loops, memory leaks
- **Maintainability**: Hard-coded values, magic numbers, unclear logic

### How It Works - Step by Step

```
1️⃣ GET FILE CONTENT
   └─ For each Python/JS/Java/Go/Rust file in PR
   └─ Fetch file content from GitHub API
   └─ Store in memory

2️⃣ CREATE SYSTEM PROMPT (GPT-4)
   └─ "You are an expert code reviewer"
   └─ Define quality checks (complexity, style, patterns, docs, perf, maintainability)
   └─ Ask GPT-4 to return JSON with issues

3️⃣ SEND TO GPT-4
   ┌─ System Message:
   │  └─ "Check for complexity, style, patterns..."
   │  └─ "Return JSON: [{"line": 10, "severity": "error", "message": "..."}]"
   │
   └─ User Message:
      └─ File: src/main.py
      └─ [File content here]
      └─ Analyze this file

4️⃣ PARSE GPT-4 RESPONSE
   └─ Extract JSON array from response
   └─ Handle markdown wrapping (```json ... ```)
   └─ Convert to typed CodeQualityIssue objects

5️⃣ FORMAT FOR GITHUB
   └─ 📋 [ERROR] src/main.py:45 - Function too complex (12 branches)
   └─ 📋 [WARNING] src/main.py:78 - Missing docstring
```

### Example JSON Response from GPT-4

```json
[
  {
    "line": 45,
    "severity": "error",
    "message": "Function has 12 branches (cyclomatic complexity). Refactor into smaller functions"
  },
  {
    "line": 78,
    "severity": "warning",
    "message": "Missing docstring. All public functions should have documentation"
  },
  {
    "line": 105,
    "severity": "info",
    "message": "Variable name 'x' is unclear. Use 'user_count' instead"
  }
]
```

### Code Walkthrough

```python
async def code_quality_agent(state) -> dict:
    """Main entry point"""
    files = state.get("files", [])  # Get files from LangGraph state
    issues = []
    
    # Process each source file
    for filepath in files:
        if filepath.endswith(('.py', '.js', '.ts', ...)):
            file_issues = await _analyze_file_with_gpt4(filepath, state)
            issues.extend(file_issues)
    
    # Format as emoji + severity + file + line + message
    formatted_issues = [
        f"📋 [ERROR] {issue['file']}:{issue['line']} - {issue['message']}"
        for issue in issues
    ]
    
    return {"code_quality_issues": formatted_issues}

async def _analyze_file_with_gpt4(filepath, state):
    """Send code to GPT-4"""
    # 1. Fetch file content
    file_content = "# code here"
    
    # 2. Create GPT-4 messages
    system_prompt = """Check for complexity, style, patterns..."""
    user_message = f"File: {filepath}\n{file_content}"
    
    # 3. Call GPT-4
    response = await llm.apredict_messages([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message)
    ])
    
    # 4. Parse response
    parsed_issues = json.loads(response_text)
    
    # 5. Return typed issues
    return [
        {"file": filepath, "line": 10, "severity": "error", "message": "..."}
    ]
```

### GPT-4 Prompt Template

```
You are an expert code reviewer. Analyze code for quality issues.

Return ONLY valid JSON array, no markdown or explanations:
[
  {"line": 10, "severity": "error|warning|info", "message": "specific issue"},
  ...
]

Check for:
1. **Complexity**: Functions > 50 lines, too many branches (>10)
2. **Style**: Naming conventions, formatting consistency
3. **Patterns**: Code smells, anti-patterns, DRY violations
4. **Documentation**: Missing docstrings, unclear variable names
5. **Performance**: Obvious inefficiencies, N+1 queries
6. **Maintainability**: Hard-coded values, magic numbers, unclear logic
```

### Why GPT-4?

- ✅ Understands **context** - knows why code is bad
- ✅ Handles **multiple languages** - same agent for Python, JS, Java, Go
- ✅ Detects **patterns** - identifies code smells humans might miss
- ✅ **Explainable** - explains WHY it's an issue
- ❌ NOT magic numbers, regex-based tools

---

## 🔐 AGENT 2: SECURITY ANALYZER

**File**: `agents/security.py`

### What It Does

Detects security vulnerabilities:

**1️⃣ Quick Secret Scan (Regex)**
- API keys: `api_key = "sk-xxxxx"`
- Passwords: `password = "secret123"`
- Tokens: `token = "ghp_xxxxx"`
- Private keys: `-----BEGIN PRIVATE KEY`
- AWS creds: `aws_secret_access_key`

**2️⃣ Deep Analysis (GPT-4)**
- **Injection**: SQL injection, command injection, XPath injection
- **Authentication**: Weak auth, bypass opportunities, hardcoded creds
- **Data**: Exposed secrets, PII, unencrypted storage
- **Cryptography**: Weak algorithms, broken implementations
- **Deserialization**: Unsafe pickle/Java serialization
- **XXE**: XML External Entity attacks
- **SSRF**: Server-Side Request Forgery
- **Race Conditions**: Time-of-check vs time-of-use
- **Access Control**: Authorization bypasses

**3️⃣ CVE Database Check**
- Scans `requirements.txt`, `pom.xml`, `package.json`
- Checks against NVD (National Vulnerability Database)
- Identifies known vulnerable package versions

### How It Works - Step by Step

```
1️⃣ QUICK REGEX SCAN (Fast)
   └─ For each file: scan for obvious secrets
   └─ Patterns: api_key, password, token, private_key, aws_credentials
   └─ Add high-confidence findings immediately
   └─ ⏱️ Very fast (milliseconds)

2️⃣ DEEP GPT-4 ANALYSIS (Thorough)
   ├─ System Prompt:
   │  └─ "You are security auditor"
   │  └─ Check 9 vulnerability categories
   │  └─ Return JSON with CVE/CWE codes
   │
   └─ For each source file:
      └─ Get file content
      └─ Send to GPT-4
      └─ Parse response for vulnerabilities

3️⃣ CVE DATABASE CHECK
   └─ Extract dependencies: requirements.txt, pom.xml
   └─ Query known CVEs (log4j, struts, jackson, etc.)
   └─ Cross-check version numbers
   └─ Return critical/high severity findings

4️⃣ AGGREGATE & PRIORITIZE
   └─ Critical (🔴) - Immediate fix required
   └─ High (🟠) - Fix before merge
   └─ Medium (🟡) - Fix in next sprint
   └─ Low (🔵) - Nice to fix
```

### Example JSON Response from GPT-4

```json
[
  {
    "line": 25,
    "severity": "critical",
    "cve": "CWE-89 (SQL Injection)",
    "message": "SQL injection: query = f'SELECT * FROM users WHERE id={id}'"
  },
  {
    "line": 42,
    "severity": "high",
    "cve": "CWE-798 (Hardcoded credentials)",
    "message": "Password hardcoded: password = 'admin123'"
  },
  {
    "line": 78,
    "severity": "medium",
    "cve": "CWE-327 (Weak crypto)",
    "message": "Using MD5 for password hashing. Use bcrypt instead"
  }
]
```

### Code Walkthrough

```python
async def security_agent(state):
    """Main security check"""
    
    # STEP 1: Quick regex scan
    secrets = await _scan_for_secrets_regex(files)
    vulnerabilities.extend(secrets)
    # Result: 🔴 [CRITICAL] src/config.py:12 - API key exposed
    
    # STEP 2: Deep GPT-4 analysis
    for filepath in files:
        vulns = await _analyze_security_with_gpt4(filepath, state)
        vulnerabilities.extend(vulns)
        # Result: 🟠 [HIGH] src/db.py:45 - SQL injection
    
    # STEP 3: Check CVEs in dependencies
    if 'requirements.txt' in files or 'pom.xml' in files:
        cve_issues = await _check_cve_database(files)
        vulnerabilities.extend(cve_issues)
        # Result: 🔴 [CRITICAL] pom.xml - log4j CVE-2021-44228
    
    # Format with emojis and severity
    formatted = [
        f"🔴 **CRITICAL** file.py:10 [CWE-89] - SQL injection"
        for vuln in vulnerabilities
    ]
    
    return {"security_issues": formatted}

async def _analyze_security_with_gpt4(filepath, state):
    """Send to GPT-4 for deep analysis"""
    system_prompt = """You are security auditor.
    Check for: auth, injection, data exposure, crypto, deserialization, XXE, SSRF, race conditions, access control.
    Return JSON: [{"line": 10, "severity": "critical|high|medium|low", "cve": "CWE-XXX", "message": "..."}]
    """
    
    response = await llm.apredict_messages([
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"File: {filepath}\n{file_content}")
    ])
    
    # Parse and return
    return json.loads(response_text)
```

### Regex Patterns for Secrets

```python
# API Keys
r'(?i)(api[_-]?key|apikey)\s*[=:]\s*["\']?([a-zA-Z0-9\-_\.]{20,})["\']?'

# Passwords
r'(?i)(password|passwd|pwd)\s*[=:]\s*["\']([^"\']+)["\']'

# Tokens
r'(?i)(secret|token|bearer)\s*[=:]\s*["\']?([a-zA-Z0-9_\-\.]{30,})["\']?'

# Private Keys
r'-----BEGIN (RSA|DSA|EC|OPENSSH|PGP) PRIVATE KEY'

# AWS Credentials
r'(?i)aws_access_key_id|aws_secret_access_key'

# GitHub Token
r'(?i)github_token|ghp_[a-zA-Z0-9]{36,255}'
```

### Why GPT-4?

- ✅ Understands **sophisticated exploits** - can see SQL injection in complex queries
- ✅ Knows **CWE/CVE codes** - provides official vulnerability classifications
- ✅ Catches **context-dependent** issues - not just patterns
- ✅ Explains **severity** - critical vs medium based on impact
- ✅ Handles **edge cases** - e.g., "is this password just a test value?"

---

## 🧪 AGENT 3: TEST COVERAGE ANALYZER

**File**: `agents/test_coverage.py`

### What It Does

Analyzes test coverage:

**Missing Tests**
- ❌ Source file exists but no corresponding test file
- ❌ New functions added without tests
- ❌ Critical paths untested

**Coverage Gaps**
- Coverage % < 80% threshold
- Untested code paths and edge cases
- Error handling not tested
- Critical functionality without tests

**Test Quality**
- ❌ Tests without assertions
- ❌ Duplicate test code (DRY violations)
- ❌ Over-mocking (brittle tests)
- ❌ Missing error case tests
- ❌ Unclear test names

### How It Works - Step by Step

```
1️⃣ SEPARATE SOURCE FROM TESTS
   ├─ Source files: main.py, utils.js, service.java
   └─ Test files: test_main.py, main.test.js, ServiceTest.java

2️⃣ CHECK FOR MISSING TESTS
   └─ For each source file:
      ├─ Look for corresponding test file
      ├─ Check test file naming conventions
      └─ If no test → Flag as gap
         📊 No tests found for src/handlers.py

3️⃣ ESTIMATE COVERAGE WITH GPT-4
   └─ For source files WITH tests:
      ├─ Get source code
      ├─ Ask GPT-4: "What % of code is tested?"
      ├─ Ask GPT-4: "What untested paths exist?"
      ├─ Ask GPT-4: "What critical tests are missing?"
      └─ If coverage < 80%:
         📊 src/handlers.py: 65% coverage (target: 80%)
            • Untested: error handling path
            • Untested: timeout scenarios
            🔴 Critical: Add test for auth bypass

4️⃣ CHECK TEST QUALITY
   └─ For test files:
      ├─ Do tests have assertions?
      ├─ Are there duplicate test setups?
      ├─ Is mocking excessive (brittle)?
      ├─ Are error cases tested?
      └─ Return quality suggestions

5️⃣ AGGREGATE GAPS
   └─ 📊 No tests found for src/utils.py
   └─ 📊 src/services.py: 55% coverage (target: 80%)
      • Untested: batch operations
      • Untested: timeout handling
      🔴 Critical: Add test for database transaction rollback
   └─ ⚠️ test_services.py: Over-mocked (uses 12 mocks, consider integration test)
```

### Example GPT-4 Response

```json
{
  "coverage_percentage": 65,
  "untested_paths": [
    "Error handling when database fails",
    "Timeout scenarios > 5 seconds",
    "Concurrent request handling"
  ],
  "edge_cases": [
    "Empty input list",
    "Null values in config",
    "Very large payloads (> 1GB)"
  ],
  "critical_missing_tests": [
    "Test for transaction rollback",
    "Test for connection pool exhaustion",
    "Test for race conditions on concurrent updates"
  ]
}
```

### Code Walkthrough

```python
async def test_coverage_agent(state):
    """Main test coverage check"""
    files = state.get("files", [])
    gaps = []
    
    # Separate source from tests
    source_files = [f for f in files if not _is_test_file(f)]
    test_files = [f for f in files if _is_test_file(f)]
    
    # STEP 1: Check for missing tests
    for source_file in source_files:
        has_test = _find_corresponding_test(source_file)
        if not has_test:
            gaps.append(f"🚨 No tests found for {source_file}")
        else:
            # STEP 2: Estimate coverage
            coverage = await _analyze_coverage_with_gpt4(source_file, state)
            gaps.extend(coverage)
            # Result: 📊 handlers.py: 65% coverage (target: 80%)
    
    # STEP 3: Check test quality
    quality_issues = await _check_test_quality(test_files)
    gaps.extend(quality_issues)
    # Result: ⚠️ test_handlers.py: Over-mocked (12 mocks)
    
    return {"test_coverage_gaps": gaps}

async def _analyze_coverage_with_gpt4(source_file, state):
    """Ask GPT-4 about coverage"""
    system_prompt = """You are test strategist.
    Return JSON:
    {
      "coverage_percentage": 0-100,
      "untested_paths": ["scenario 1"],
      "critical_missing_tests": ["test name"]
    }
    
    Focus on: happy path, error paths, edge cases, integration, security, performance
    """
    
    response = await llm.apredict_messages([
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Source: {source_file}\n{source_content}")
    ])
    
    coverage_data = json.loads(response_text)
    
    # Build gap messages
    coverage_pct = coverage_data.get("coverage_percentage")
    if coverage_pct < 80:
        gaps.append(f"📊 {source_file}: {coverage_pct}% coverage (target: 80%)")
    
    for path in coverage_data.get("untested_paths", []):
        gaps.append(f"  • Untested: {path}")
    
    for test in coverage_data.get("critical_missing_tests", []):
        gaps.append(f"  🔴 Critical: Add test for {test}")
    
    return gaps

def _is_test_file(filepath: str) -> bool:
    """Detect test files"""
    test_indicators = ['test_', '_test.', 'spec.', '.spec.', 'tests/', '__tests__/']
    return any(indicator in filepath.lower() for indicator in test_indicators)
```

### Test File Detection Logic

```python
# ✅ Detected as test files
tests/test_main.py
test/main_test.py
main_test.py
main.test.py
main.spec.py
__tests__/main.js

# ❌ Detected as source files
src/main.py
lib/main.js
services/main.java
```

### Why GPT-4?

- ✅ Understands **code intent** - knows what SHOULD be tested
- ✅ Identifies **edge cases** - boundary conditions humans miss
- ✅ Suggests **meaningful tests** - not just generic coverage
- ✅ Evaluates **test quality** - over-mocking, missing assertions
- ✅ Prioritizes **critical tests** - auth, transactions, concurrency

---

## 🧠 HOW LANGRAPH ORCHESTRATOR WORKS

**File**: `agents/orchestrator.py`

```python
# Define state schema
class ReviewState(TypedDict):
    files: list[str]
    owner: str
    repo: str
    pr_number: int
    sha: str
    
    # Agent outputs
    code_quality_issues: list[str]
    security_issues: list[str]
    test_coverage_gaps: list[str]
    all_issues: list[str]

# Build graph
workflow = StateGraph(ReviewState)

# Add nodes (agents)
workflow.add_node("code_quality", code_quality_agent)
workflow.add_node("security", security_agent)
workflow.add_node("test_coverage", test_coverage_agent)
workflow.add_node("aggregate", aggregate_findings)

# Connect edges
workflow.add_edge("code_quality", "security")     # → Chain execution
workflow.add_edge("security", "test_coverage")
workflow.add_edge("test_coverage", "aggregate")
workflow.add_edge("aggregate", END)

# Run
graph = workflow.compile()
result = await graph.ainvoke(state)
```

### Execution Flow

```
ReviewState (input)
    ↓
code_quality_agent
    • Gets state.files
    • Returns code_quality_issues
    ↓
security_agent
    • Gets state (including code_quality_issues from previous node)
    • Returns security_issues
    ↓
test_coverage_agent
    • Gets state (including previous results)
    • Returns test_coverage_gaps
    ↓
aggregate_findings
    • Combines: code_quality_issues + security_issues + test_coverage_gaps
    • Returns all_issues
    ↓
ReviewState (output) - includes all_issues
```

---

## 🚀 COMPLETE REQUEST FLOW

```
1. GitHub PR event → GitHub webhook
   
2. Spring Boot receives webhook
   WebhookController.handleWebhook()
   ├─ Verify HMAC-SHA256 signature
   ├─ Parse JSON payload
   └─ Call agentService.triggerReview()

3. Spring Boot calls Python agents
   AgentOrchestrationService.triggerReview()
   └─ POST http://agents:8000/analyze
      ├─ owner: "username"
      ├─ repo: "reponame"
      ├─ pr_number: 123
      ├─ sha: "abc123..."
      └─ files: ["src/main.py", "tests/test.py"]

4. FastAPI receives request
   main.py: @app.post("/analyze")
   └─ Call orchestrator.run_review_workflow()

5. LangGraph Orchestrator runs
   orchestrator.py
   ├─ code_quality_agent(state) → ["issue1", "issue2"]
   ├─ security_agent(state) → ["vuln1", "vuln2"]
   ├─ test_coverage_agent(state) → ["gap1", "gap2"]
   └─ aggregate_findings() → all_issues

6. Each agent calls GPT-4
   Each agent independently:
   ├─ Fetches file content
   ├─ Creates system prompt with checklist
   ├─ Sends to GPT-4 API
   └─ Parses JSON response

7. FastAPI returns results
   /analyze → 200 OK
   {
     "code_quality": {"issues": [...]},
     "security": {"vulnerabilities": [...]},
     "test_coverage": {"gaps": [...]},
     "all_issues": [...]
   }

8. Spring Boot posts to GitHub
   AgentOrchestrationService.postReviewFindings()
   ├─ Format findings as GitHub comment
   ├─ POST /repos/{owner}/{repo}/pulls/{pr}/reviews
   └─ GitHub renders comment on PR

9. PR author sees findings
   GitHub PR page:
   ┌─ Code Quality Issues (10 findings)
   ├─ Security Issues (3 findings)
   └─ Test Coverage Gaps (5 findings)
```

---

## 📊 Summary Table

| Agent | Checks | GPT-4 Input | Output | Speed |
|-------|--------|------------|--------|-------|
| **Code Quality** | Complexity, style, patterns, docs, perf, maintainability | Full source code | Line number + message | ~2-5s/file |
| **Security** | Secrets (regex + GPT), injection, auth, crypto, CVEs | Source + dependencies | CWE/CVE codes + severity | ~3-8s/file |
| **Test Coverage** | Missing tests, coverage %, untested paths, test quality | Source code + tests | Coverage % + scenarios | ~2-4s/file |

---

## 🔧 Setup for GPT-4

```bash
# 1. Install requirements
pip install -r requirements.txt

# 2. Set OpenAI API key
export OPENAI_API_KEY="sk-..."

# 3. Run agents
python -m uvicorn main:app --reload

# 4. Test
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

**All three agents now use GPT-4 for intelligent, context-aware analysis! 🎉**
