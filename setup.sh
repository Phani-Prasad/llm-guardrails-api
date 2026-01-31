#!/bin/bash

echo "=================================="
echo "🛡️  LLM Guardrails API Setup"
echo "=================================="

# Create necessary directories
echo "Creating directories..."
mkdir -p app/models
mkdir -p app/services
mkdir -p app/adapters
mkdir -p app/policies
mkdir -p config
mkdir -p examples

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Download spaCy model for PII detection
echo "Downloading spaCy model..."
python -m spacy download en_core_web_sm

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your API keys"
fi

echo ""
echo "=================================="
echo "✅ Setup complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys"
echo "2. Run: python -m app.main"
echo "3. Visit: http://localhost:8000/docs"
echo ""
