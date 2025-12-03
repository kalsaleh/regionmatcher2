# 🚀 Quick Start Guide

## Your Application is Now Running!

**Frontend:** http://localhost:3001
**Backend:** http://localhost:8000

---

## ✅ What's Working

✅ Backend API (Python/FastAPI) on port 8000
✅ Frontend UI (React) on port 3001
✅ OpenAI Integration (ChatGPT GPT-4o)
✅ Supabase Database
✅ Environment variables properly loaded

---

## 🎯 What This Tool Does

This is a **Company Analysis Tool** that uses AI to:

1. **Classify** companies into regions (EMEA, AMER, APAC)
2. **Enrich** company data (headquarters, employees, revenue, funding, etc.)

### Available AI Providers

- **Claude** (Anthropic) - Most detailed reasoning
- **Gemini** (Google) - Fastest responses
- **ChatGPT** (OpenAI) - ✅ Currently working with your API key

---

## 📝 How to Use

### 1. Open the Application

Navigate to: http://localhost:3001

### 2. Upload Company Data

**Test file available at:**
```
/tmp/cc-agent/61012691/project/test_companies_openai.csv
```

Or upload your own CSV/Excel with columns:
- Company Name (required)
- Website or Domain (recommended)
- Headquarters (optional)
- Employees (optional)

### 3. Choose Analysis Mode

**Classification Mode:** Determine company regions (EMEA/AMER/APAC)
**Enrichment Mode:** Extract detailed company information

### 4. Select AI Provider

Look for these checkboxes:
- 🟣 **AI Analysis - Claude Sonnet 4** (needs API key)
- 🔵 **AI Analysis - ChatGPT (GPT-4o)** ✅ Ready to use!
- 🟢 **AI Analysis - Gemini 2.5 Pro** (needs API key)
- 🌐 **Domain Analysis** (Free, no API key needed)

You can also enable **Web Research** for more accurate results.

### 5. Run Analysis

Click **"Analyze Accounts"** and watch the progress!

---

## 🔑 Adding More API Keys

Edit the `.env` file in the project root:

```bash
cd /tmp/cc-agent/61012691/project
nano .env
```

Add your keys:
```env
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
GOOGLE_API_KEY=AIzaSyB-your-key-here
OPENAI_API_KEY=sk-proj-your-key-here  # Already configured
```

### Get API Keys Here:
- **Claude:** https://console.anthropic.com/
- **Gemini:** https://aistudio.google.com/app/apikey
- **ChatGPT:** https://platform.openai.com/api-keys

After adding keys, restart the backend:
```bash
pkill -f "python server.py"
cd /tmp/cc-agent/61012691/project/backend
venv/bin/python server.py &
```

---

## 🚀 Starting/Stopping

### Easy Way: Use the Startup Script

```bash
cd /tmp/cc-agent/61012691/project
./start.sh
```

### Manual Start

**Backend:**
```bash
cd /tmp/cc-agent/61012691/project/backend
venv/bin/python server.py &
```

**Frontend:**
```bash
cd /tmp/cc-agent/61012691/project/frontend
npm start &
```

### Stop Servers

```bash
pkill -f "python server.py"
pkill -f "npm start"
```

---

## 📊 Example: Analyzing Companies

### Input CSV:
```csv
Company Name,Website
Stripe,https://stripe.com
Toyota,https://toyota.com
Spotify,https://spotify.com
```

### Output (Classification Mode):
- **Stripe** → AMER (San Francisco, USA)
- **Toyota** → APAC (Toyota City, Japan)
- **Spotify** → EMEA (Stockholm, Sweden)

### Output (Enrichment Mode):
Extracts:
- Founding date & country
- Headquarters location
- Employee count & range
- Revenue & funding data
- Business type
- Revenue model
- Detailed description

---

## 🗂️ Project Structure

```
/tmp/cc-agent/61012691/project/
├── .env                          # Environment variables (API keys)
├── start.sh                      # Easy startup script
├── test_companies_openai.csv     # Test data
│
├── backend/                      # Python FastAPI server
│   ├── server.py                 # Main API
│   ├── llm_helper.py             # AI integrations
│   ├── enrichment_service.py     # Data enrichment
│   ├── web_research_service.py   # Web scraping
│   ├── supabase_client.py        # Database
│   └── venv/                     # Python environment
│
└── frontend/                     # React UI
    ├── src/App.js                # Main application
    ├── .env                      # Frontend config
    └── node_modules/             # Node packages
```

---

## 🐛 Troubleshooting

### Backend Not Starting

```bash
cd /tmp/cc-agent/61012691/project/backend
tail -f /tmp/backend.log
```

**Common fixes:**
- Recreate venv: `rm -rf venv && ./start.sh`
- Check .env file exists in project root

### Frontend Not Starting

```bash
cd /tmp/cc-agent/61012691/project/frontend
tail -f /tmp/frontend.log
```

**Common fixes:**
- Reinstall deps: `rm -rf node_modules && npm install --legacy-peer-deps`
- Check frontend/.env exists

### OpenAI Not Working

1. Verify API key in `.env` file
2. Check key is valid at: https://platform.openai.com/api-keys
3. Ensure billing is set up (GPT-4o requires paid account)
4. Restart backend after changing .env

### Port Conflicts

**Frontend using wrong port?**
Edit `frontend/.env`:
```env
PORT=3001  # Change to any available port
```

**Backend using wrong port?**
Backend always uses port 8000 (configurable in `server.py`)

---

## 📚 Advanced Features

### Batch Processing
Upload CSVs with thousands of companies - the tool processes them in parallel.

### Progress Tracking
Real-time progress bars show analysis status.

### Caching
Results are cached in Supabase to avoid re-analyzing the same companies.

### Export Results
Download results as CSV or Excel with all enriched data.

### Multiple Methods
Run multiple AI providers simultaneously to compare results.

---

## 💡 Tips

1. **Domain Analysis is free** - Use it first to test the tool
2. **Web Research improves accuracy** - Enable it for better results
3. **Medium depth is recommended** - Good balance of speed/accuracy
4. **Compare AI providers** - Different AIs excel at different tasks
5. **Check the cache** - View cached results to save API costs

---

## 🎉 You're All Set!

Your application is running and ready to analyze companies!

Open http://localhost:3001 and start exploring! 🚀
