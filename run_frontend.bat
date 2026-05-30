@echo off
echo Starting frontend...
cd /d "%~dp0\frontend"
npm install
npm run dev
