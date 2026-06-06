# ⚡ 15-Minute Quick Start

**Just want to run it NOW? Follow this.**

---

## 🎯 THE ABSOLUTE MINIMUM

### **Option 1: Docker (EASIEST - 3 commands)**

```bash
# 1. Clone or navigate to project
cd /path/to/PrReviewAgent

# 2. Create .env with your tokens
# Edit .env file and add:
GITHUB_TOKEN=ghp_your_token_here
GITHUB_WEBHOOK_SECRET=your_secret_here
OPENAI_API_KEY=sk_your_key_here

# 3. Start everything
docker-compose up -d

# Done! Services running:
# - Backend: http://localhost:8080
# - Agents: http://localhost:8000
# - Redis: localhost:6379
```

**Check if working:**
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy"}
```

---

### **Option 2: Local (4 separate terminals)**

**Terminal 1: Redis**
```bash
redis-server
```

**Terminal 2: Backend**
```bash
cd backend
mvn spring-boot:run
```

**Terminal 3: Agents**
```bash
cd agents
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

**Terminal 4: Test**
```bash
# Wait for all 3 to start, then test
curl http://localhost:8000/health
```

---

## 🌐 Connect to GitHub

```
1. Add webhook to GitHub repo:
   Settings → Webhooks → Add webhook
   
2. Fill in:
   URL: http://localhost:8080/api/webhook  (or ngrok URL)
   Secret: your_webhook_secret
   Events: Pull requests
   Active: ✓

3. Create a test PR
   
4. Wait 10-30 seconds...
   
5. 🎉 Comments appear on PR!
```

---

## 📝 How to Get Tokens

**GitHub Token:**
```
GitHub → Settings → Developer settings → Personal access tokens
→ Generate new token → Copy (token starts with ghp_)
```

**OpenAI Key:**
```
platform.openai.com → API keys → Create new secret key → Copy
```

**Webhook Secret:**
```
Any random string: mysecretkey123 or use:
openssl rand -base64 32
```

---

## ✅ Verify It Works

```bash
# Test backend
curl http://localhost:8080/api/health
# Response: OK

# Test agents
curl http://localhost:8000/health
# Response: {"status": "healthy", ...}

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
# Response: JSON with code_quality, security, test_coverage
```

---

## 🚀 Create Test PR

```bash
# Create test repo
mkdir test && cd test
git init
git config user.email "test@test.com"
git config user.name "Test"

# Push to GitHub
git remote add origin https://github.com/YOUR_USERNAME/test-repo.git

# Create file
echo "print('test')" > main.py
git add main.py
git commit -m "test"
git push -u origin main

# Create branch & PR
git checkout -b feature/test
echo "print('bad code with issues')" >> main.py
git add main.py
git commit -m "add bad code"
git push origin feature/test

# Go to GitHub → Create Pull Request
# Wait 10-30 seconds...
# 🎉 Bot comments appear!
```

---

## 🐛 Quick Fixes

**Services won't start?**
```bash
# Check logs
docker-compose logs -f

# Restart
docker-compose restart

# Full rebuild
docker-compose down
docker-compose up -d --build
```

**Can't reach agents?**
```bash
# Verify running
docker-compose ps

# Test connection
curl http://localhost:8000/health
```

**Webhook not triggering?**
```bash
# Check it was added
GitHub Settings → Webhooks → See your URL

# Check secret matches
echo $GITHUB_WEBHOOK_SECRET
# Compare with GitHub webhook config

# View delivery logs
GitHub Webhooks → Recent Deliveries
# Should show "200" responses
```

---

**For detailed steps, see RUNGUIDE.md**

**For testing examples, see TESTING.md**

**For agent explanations, see AGENTS_EXPLAINED.md**
