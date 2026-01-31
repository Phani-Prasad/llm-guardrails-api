# 🛡️ LLM Guardrails & Governance API

A plug-and-play REST API for adding guardrails and governance to any LLM/SLM usage.

## ✨ Features

- **🔒 PII Masking** - Automatic detection and masking of sensitive information
- **🚨 Prompt Injection Detection** - Protect against malicious prompts
- **✅ Output Schema Validation** - Ensure responses meet requirements
- **📊 Central Audit Logging** - Track all LLM interactions
- **🔌 Multi-Model Support** - OpenAI, Gemini, Ollama, vLLM
- **📋 Policy Management** - JSON-based policy configuration
- **🎯 Custom Rules Engine** - Flexible governance rules

## 🏗️ Architecture

```
llm-guardrails-api/
├── app/
│   ├── main.py              # FastAPI application
│   ├── models/              # Data models
│   ├── services/            # Core services
│   │   ├── pii_detector.py
│   │   ├── prompt_guard.py
│   │   ├── validator.py
│   │   └── audit_logger.py
│   ├── adapters/            # LLM adapters
│   │   ├── openai_adapter.py
│   │   ├── gemini_adapter.py
│   │   └── ollama_adapter.py
│   └── policies/            # Policy engine
│       └── policy_engine.py
├── config/
│   └── policies.json        # Policy configurations
├── requirements.txt
└── .env
```

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys

# Run the server
python -m app.main
```

### Basic Usage

```python
import requests

# Send a request through guardrails
response = requests.post('http://localhost:8000/api/llm/chat', json={
    "provider": "openai",
    "model": "gpt-4o-mini",
    "messages": [{"role": "user", "content": "Hello!"}],
    "policy_id": "default"
})
```

## 📡 API Endpoints

### LLM Proxy
- `POST /api/llm/chat` - Send chat request with guardrails
- `POST /api/llm/completion` - Send completion request with guardrails

### Policy Management
- `GET /api/policies` - List all policies
- `POST /api/policies` - Create new policy
- `GET /api/policies/{id}` - Get policy details
- `PUT /api/policies/{id}` - Update policy
- `DELETE /api/policies/{id}` - Delete policy

### Audit & Monitoring
- `GET /api/audit/logs` - Get audit logs
- `GET /api/audit/stats` - Get usage statistics
- `GET /api/audit/violations` - Get policy violations

### Health & Status
- `GET /health` - Health check
- `GET /api/status` - System status

## 🔧 Configuration

### Policy Configuration (policies.json)

```json
{
  "default": {
    "name": "Default Policy",
    "pii_masking": {
      "enabled": true,
      "entities": ["PERSON", "EMAIL", "PHONE", "SSN", "CREDIT_CARD"]
    },
    "prompt_injection": {
      "enabled": true,
      "sensitivity": "medium"
    },
    "output_validation": {
      "enabled": true,
      "max_tokens": 2000,
      "blocked_patterns": ["harmful", "illegal"]
    },
    "rate_limiting": {
      "requests_per_minute": 60
    }
  }
}
```

## 🛠️ Features in Detail

### 1. PII Masking
Uses Presidio for detecting and masking:
- Names, emails, phone numbers
- SSN, credit cards, addresses
- Custom entity patterns

### 2. Prompt Injection Detection
Detects malicious patterns:
- Jailbreak attempts
- System prompt leaks
- Instruction overrides

### 3. Output Validation
Validates responses for:
- Schema compliance
- Content safety
- Token limits
- Blocked patterns

### 4. Audit Logging
Tracks:
- All requests/responses
- Policy violations
- PII detections
- Performance metrics

## 📦 Dependencies

- FastAPI - Web framework
- Presidio - PII detection
- spaCy - NLP processing
- PostgreSQL - Audit storage
- OpenAI/Gemini/Ollama - LLM providers

## 🔒 Security

- API key authentication
- Rate limiting
- Request validation
- Encrypted audit logs
- PII redaction in logs

## 📈 Monitoring

- Request/response logging
- Performance metrics
- Policy violation alerts
- Usage statistics

## 🎯 Use Cases

- Enterprise LLM deployments
- Compliance requirements (GDPR, HIPAA)
- Multi-tenant applications
- Development/testing environments
- Production safety nets

## 📄 License

MIT License
