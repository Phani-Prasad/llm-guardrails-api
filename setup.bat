@echo off
echo ==================================
echo 🛡️  LLM Guardrails API Setup
echo ==================================

REM Create necessary directories
echo Creating directories...
if not exist app\models mkdir app\models
if not exist app\services mkdir app\services
if not exist app\adapters mkdir app\adapters
if not exist app\policies mkdir app\policies
if not exist config mkdir config
if not exist examples mkdir examples

REM Install Python dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Download spaCy model for PII detection
echo Downloading spaCy model...
python -m spacy download en_core_web_sm

REM Create .env if it doesn't exist
if not exist .env (
    echo Creating .env file...
    copy .env.example .env
    echo ⚠️  Please edit .env and add your API keys
)

echo.
echo ==================================
echo ✅ Setup complete!
echo ==================================
echo.
echo Next steps:
echo 1. Edit .env and add your API keys
echo 2. Run: python -m app.main
echo 3. Visit: http://localhost:8000/docs
echo.
pause
