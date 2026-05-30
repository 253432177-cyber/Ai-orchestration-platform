#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# AI Agent Orchestration Platform — One-command local setup
# Usage: bash setup.sh
# ─────────────────────────────────────────────────────────────
set -euo pipefail

echo "==> Checking prerequisites…"
python3 --version || { echo "ERROR: python3 not found"; exit 1; }
node --version    || { echo "ERROR: node not found"; exit 1; }
npm --version     || { echo "ERROR: npm not found"; exit 1; }

echo "==> Setting up Python virtual environment…"
python3 -m venv .venv
source .venv/bin/activate

echo "==> Installing backend dependencies…"
pip install --upgrade pip -q
pip install -r backend/requirements.txt -q

echo "==> Installing frontend dependencies…"
cd frontend && npm install -q && cd ..

echo "==> Creating .env from .env.example (if not present)…"
if [ ! -f .env ]; then
  cp .env.example .env
  echo ""
  echo "  ⚠  .env created from .env.example."
  echo "  →  Edit .env and set your GROQ_API_KEY before starting."
  echo ""
fi

echo ""
echo "✅  Setup complete!"
echo ""
echo "  Start backend:   source .venv/bin/activate && uvicorn backend.main:app --reload"
echo "  Start frontend:  cd frontend && npm run dev"
echo ""
echo "  Or use Docker:   docker-compose up --build"
echo ""
