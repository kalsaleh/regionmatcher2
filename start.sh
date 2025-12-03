#!/bin/bash

# Company Analysis Tool - Startup Script
# This script starts both backend and frontend servers

cd "$(dirname "$0")"

echo "🚀 Starting Company Analysis Tool..."
echo ""

# Start Backend
echo "📦 Starting Backend (Port 8000)..."
cd backend
if [ ! -d "venv" ]; then
    echo "   Creating Python virtual environment..."
    python3 -m venv venv --without-pip
    curl -sS https://bootstrap.pypa.io/get-pip.py | venv/bin/python3 -q
    venv/bin/pip install -q supabase anthropic google-generativeai openai fastapi uvicorn python-multipart pandas openpyxl python-dotenv aiohttp beautifulsoup4 requests
fi

venv/bin/python server.py > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo "   ✅ Backend started (PID: $BACKEND_PID)"
cd ..

# Start Frontend
echo ""
echo "🌐 Starting Frontend (Port 3001)..."
cd frontend
if [ ! -d "node_modules" ]; then
    echo "   Installing Node dependencies (this may take a minute)..."
    npm install --legacy-peer-deps > /dev/null 2>&1
fi

npm start > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
echo "   ✅ Frontend started (PID: $FRONTEND_PID)"
cd ..

echo ""
echo "⏳ Waiting for servers to start..."
sleep 8

echo ""
echo "═══════════════════════════════════════════════"
echo "✅ Company Analysis Tool is ready!"
echo "═══════════════════════════════════════════════"
echo ""
echo "🌐 Frontend:  http://localhost:3001"
echo "🔧 Backend:   http://localhost:8000"
echo ""
echo "📝 Logs:"
echo "   Backend:  tail -f /tmp/backend.log"
echo "   Frontend: tail -f /tmp/frontend.log"
echo ""
echo "🛑 To stop:"
echo "   pkill -f 'python server.py'"
echo "   pkill -f 'npm start'"
echo ""
