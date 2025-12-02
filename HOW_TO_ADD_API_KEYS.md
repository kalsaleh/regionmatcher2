# How to Add Your API Keys

## 📍 File Location

The `.env` file is located in the **project root directory**:

```
/tmp/cc-agent/61012691/project/.env
```

## 📝 How to Edit

### Option 1: Using a Text Editor

```bash
# Navigate to the project directory
cd /tmp/cc-agent/61012691/project

# Open the file with your favorite editor
nano .env
# or
vim .env
# or
code .env
```

### Option 2: View Current Contents

```bash
cat /tmp/cc-agent/61012691/project/.env
```

## 🔑 What to Add

Replace these placeholders with your actual API keys:

```env
ANTHROPIC_API_KEY=your_anthropic_key_here
GOOGLE_API_KEY=your_google_key_here
OPENAI_API_KEY=your_openai_key_here
```

### Example (with fake keys):

```env
ANTHROPIC_API_KEY=sk-ant-api03-abc123xyz...
GOOGLE_API_KEY=AIzaSyB1234567890abcdefg...
OPENAI_API_KEY=sk-proj-123456789abcdef...
```

## 🌐 Where to Get API Keys

### Claude (Anthropic)
1. Go to: https://console.anthropic.com/
2. Sign up or log in
3. Navigate to "API Keys"
4. Create a new key
5. Copy and paste into `.env`

### Gemini (Google)
1. Go to: https://aistudio.google.com/app/apikey
2. Sign in with Google account
3. Click "Create API Key"
4. Copy and paste into `.env`

### ChatGPT (OpenAI)
1. Go to: https://platform.openai.com/api-keys
2. Sign up or log in
3. Click "Create new secret key"
4. Copy and paste into `.env`
5. **Note:** You'll need to add billing info to use GPT-4o

## 🔄 After Adding Keys

**Restart the backend server:**

```bash
cd /tmp/cc-agent/61012691/project/backend

# Stop current server (if running)
pkill -f "python server.py"

# Start it again
venv/bin/python server.py
```

The server will automatically load your new API keys!

## ⚠️ Important Notes

1. **Never share your API keys** - they are like passwords
2. **Don't commit the `.env` file** to git (it's already in `.gitignore`)
3. **You only need the keys for the providers you want to use**
   - Want to use only ChatGPT? Just add OPENAI_API_KEY
   - Want to use all three? Add all three keys
4. **Domain-based analysis works without any API keys** - it's free!

## 🧪 Testing

After adding your keys, you can test them by:

1. Opening http://localhost:3000
2. Uploading a CSV file with company data
3. Selecting an AI method (Claude, Gemini, or ChatGPT)
4. Running the analysis

If your key is invalid, you'll see an error message.

## 📂 Project Structure

```
/tmp/cc-agent/61012691/project/
├── .env                 ← YOUR API KEYS GO HERE
├── backend/
│   ├── server.py
│   └── venv/
└── frontend/
    └── src/
```
