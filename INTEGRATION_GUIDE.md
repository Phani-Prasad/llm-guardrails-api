# 🔌 Integration Guide

Complete guide for integrating the LLM Guardrails API into your applications.

## Table of Contents
1. [Quick Start](#quick-start)
2. [Python Integration](#python-integration)
3. [JavaScript/Node.js Integration](#javascriptnodejs-integration)
4. [React Integration](#react-integration)
5. [REST API Reference](#rest-api-reference)
6. [Authentication](#authentication)
7. [Error Handling](#error-handling)
8. [Best Practices](#best-practices)

---

## Quick Start

### 1. Start the Guardrails API Server

```bash
cd llm-guardrails-api
python -m app.main
```

Server runs on: `http://localhost:8000`

### 2. Get Your API Key

Default API key: `dev-key-12345` (change in `.env` for production)

### 3. Make Your First Request

```bash
curl -X POST "http://localhost:8000/api/llm/chat" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-key-12345" \
  -d '{
    "provider": "openai",
    "model": "gpt-4o-mini",
    "messages": [{"role": "user", "content": "Hello!"}],
    "policy_id": "default"
  }'
```

---

## Python Integration

### Installation

```bash
pip install requests
```

### Basic Usage

```python
import requests

GUARDRAILS_API = "http://localhost:8000"
API_KEY = "dev-key-12345"

def chat_with_guardrails(message):
    response = requests.post(
        f"{GUARDRAILS_API}/api/llm/chat",
        headers={
            "Content-Type": "application/json",
            "X-API-Key": API_KEY
        },
        json={
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": message}],
            "policy_id": "default"
        }
    )
    return response.json()

# Use it
result = chat_with_guardrails("What is AI?")
print(result['content'])
print(f"PII Detected: {result['guardrails_applied']['pii_masking']['pii_detected']}")
```

### Using the Client Class

```python
from examples.python_client import GuardrailsClient

client = GuardrailsClient()

# Simple chat
response = client.chat(
    messages=[{"role": "user", "content": "Hello!"}]
)

# With custom policy
response = client.chat(
    messages=[{"role": "user", "content": "Hello!"}],
    policy_id="strict"
)

# Get statistics
stats = client.get_stats()
print(f"Total requests: {stats['total_requests']}")
```

### Integration with Existing LLM Code

**Before (Direct OpenAI):**
```python
from openai import OpenAI

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

**After (With Guardrails):**
```python
from examples.python_client import GuardrailsClient

client = GuardrailsClient()
response = client.chat(
    messages=[{"role": "user", "content": "Hello"}]
)
print(response['content'])
# Now you also get: PII masking, injection detection, audit logs!
```

---

## JavaScript/Node.js Integration

### Installation

```bash
npm install axios
```

### Basic Usage

```javascript
const axios = require('axios');

const GUARDRAILS_API = 'http://localhost:8000';
const API_KEY = 'dev-key-12345';

async function chatWithGuardrails(message) {
  const response = await axios.post(
    `${GUARDRAILS_API}/api/llm/chat`,
    {
      provider: 'openai',
      model: 'gpt-4o-mini',
      messages: [{ role: 'user', content: message }],
      policy_id: 'default'
    },
    {
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': API_KEY
      }
    }
  );
  
  return response.data;
}

// Use it
chatWithGuardrails('What is AI?').then(result => {
  console.log(result.content);
  console.log(`PII Detected: ${result.guardrails_applied.pii_masking.pii_detected}`);
});
```

### Using the Client Class

```javascript
const GuardrailsClient = require('./examples/javascript_client');

const client = new GuardrailsClient();

// Simple chat
const response = await client.chat({
  messages: [{ role: 'user', content: 'Hello!' }]
});

// With custom policy
const response = await client.chat({
  messages: [{ role: 'user', content: 'Hello!' }],
  policyId: 'strict'
});

// Get statistics
const stats = await client.getStats();
console.log(`Total requests: ${stats.total_requests}`);
```

---

## React Integration

### Installation

```bash
npm install axios
```

### Custom Hook

```jsx
import { useState } from 'react';
import axios from 'axios';

function useGuardrails() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const sendMessage = async (message, options = {}) => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post(
        'http://localhost:8000/api/llm/chat',
        {
          provider: options.provider || 'openai',
          model: options.model || 'gpt-4o-mini',
          messages: [{ role: 'user', content: message }],
          policy_id: options.policyId || 'default'
        },
        {
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': 'dev-key-12345'
          }
        }
      );

      setLoading(false);
      return response.data;
    } catch (err) {
      setLoading(false);
      setError(err.message);
      throw err;
    }
  };

  return { sendMessage, loading, error };
}

// Use in component
function ChatComponent() {
  const { sendMessage, loading, error } = useGuardrails();
  const [response, setResponse] = useState(null);

  const handleSend = async () => {
    const result = await sendMessage('Hello!');
    setResponse(result);
  };

  return (
    <div>
      <button onClick={handleSend} disabled={loading}>
        Send Message
      </button>
      {loading && <p>Loading...</p>}
      {error && <p>Error: {error}</p>}
      {response && <p>{response.content}</p>}
    </div>
  );
}
```

See `examples/react_integration.jsx` for complete examples.

---

## REST API Reference

### Chat Endpoint

**POST** `/api/llm/chat`

**Headers:**
- `Content-Type: application/json`
- `X-API-Key: your-api-key`

**Request Body:**
```json
{
  "provider": "openai",
  "model": "gpt-4o-mini",
  "messages": [
    {"role": "user", "content": "Hello!"}
  ],
  "policy_id": "default",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**Response:**
```json
{
  "content": "Hello! How can I help you?",
  "provider": "openai",
  "model": "gpt-4o-mini",
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 8,
    "total_tokens": 18
  },
  "guardrails_applied": {
    "pii_masking": {
      "enabled": true,
      "pii_detected": 0,
      "entities_found": []
    },
    "prompt_injection": {
      "enabled": true,
      "detected": false,
      "confidence": 0.0
    },
    "output_validation": {
      "enabled": true,
      "is_valid": true,
      "violations": []
    }
  },
  "violations": [],
  "request_id": "uuid-here"
}
```

### Other Endpoints

- `GET /api/policies` - List policies
- `GET /api/policies/{id}` - Get policy details
- `POST /api/policies` - Create policy
- `GET /api/audit/logs` - Get audit logs
- `GET /api/audit/stats` - Get statistics
- `GET /health` - Health check

Full API docs: http://localhost:8000/docs

---

## Authentication

### API Key Authentication

All requests require an API key in the header:

```
X-API-Key: your-api-key
```

**Set your API key in `.env`:**
```env
API_KEY=your-secure-api-key-here
```

**For production:**
- Use strong, random API keys
- Rotate keys regularly
- Use different keys per client/environment
- Store keys securely (environment variables, secrets manager)

---

## Error Handling

### Common Errors

**401 Unauthorized**
```json
{"detail": "Invalid API key"}
```
Solution: Check your API key

**400 Bad Request - Prompt Injection**
```json
{
  "error": "Prompt injection detected",
  "patterns": ["ignore previous instructions"],
  "request_id": "uuid"
}
```
Solution: Modify your prompt or use permissive policy

**400 Bad Request - Output Validation**
```json
{
  "error": "Output validation failed",
  "violations": ["Output exceeds max tokens"],
  "request_id": "uuid"
}
```
Solution: Adjust policy or request parameters

**500 Internal Server Error**
```json
{"detail": "LLM provider error: ..."}
```
Solution: Check LLM provider API key and status

### Error Handling Example

```python
try:
    response = client.chat(messages=[...])
except requests.exceptions.HTTPError as e:
    if e.response.status_code == 400:
        error_data = e.response.json()
        if "Prompt injection" in error_data.get("error", ""):
            print("Your prompt was blocked for safety")
        elif "Output validation" in error_data.get("error", ""):
            print("Response didn't meet policy requirements")
    elif e.response.status_code == 401:
        print("Invalid API key")
    else:
        print(f"Error: {e}")
```

---

## Best Practices

### 1. Choose the Right Policy

- **Default**: General use, balanced security
- **Strict**: High-security environments (healthcare, finance)
- **Permissive**: Development/testing

### 2. Monitor Audit Logs

```python
# Check for violations regularly
logs = client.get_audit_logs(has_violations=True)
if logs['total'] > 0:
    print(f"Warning: {logs['total']} violations detected")
```

### 3. Handle PII Appropriately

```python
response = client.chat(messages=[...])
if response['guardrails_applied']['pii_masking']['pii_detected'] > 0:
    print("PII was detected and masked")
    # Log for compliance
```

### 4. Use Request IDs for Debugging

```python
response = client.chat(messages=[...])
request_id = response['request_id']
# Store request_id for support/debugging
```

### 5. Implement Retry Logic

```python
import time

def chat_with_retry(client, messages, max_retries=3):
    for attempt in range(max_retries):
        try:
            return client.chat(messages=messages)
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)  # Exponential backoff
```

### 6. Cache Responses (Optional)

```python
import hashlib
import json

cache = {}

def cached_chat(client, messages):
    key = hashlib.md5(json.dumps(messages).encode()).hexdigest()
    if key in cache:
        return cache[key]
    
    response = client.chat(messages=messages)
    cache[key] = response
    return response
```

---

## Production Deployment

### Environment Variables

```env
# Production settings
API_KEY=strong-random-key-here
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...

# Database (recommended for production)
DATABASE_URL=postgresql://user:pass@host:5432/db
REDIS_URL=redis://host:6379/0

# Security
SECRET_KEY=your-secret-key
ALGORITHM=HS256

# Logging
LOG_LEVEL=INFO
AUDIT_RETENTION_DAYS=90
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "-m", "app.main"]
```

### Scaling Considerations

- Use PostgreSQL for persistent audit logs
- Use Redis for rate limiting across instances
- Deploy behind a load balancer
- Monitor with Prometheus/Grafana
- Set up alerts for violations

---

## Support

- API Documentation: http://localhost:8000/docs
- Examples: `examples/` directory
- Issues: Check logs and audit trail

Happy integrating! 🛡️
