"""
LLM Guardrails & Governance API
Main FastAPI application
"""

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import json
import time
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from app.models.schemas import (
    LLMRequest, LLMResponse, Policy, AuditLog,
    SystemStatus, AuditQueryParams, PolicyCreateRequest
)
from app.services.pii_detector import PIIDetector
from app.services.prompt_guard import PromptGuard
from app.services.validator import OutputValidator
from app.adapters.openai_adapter import OpenAIAdapter
from app.adapters.gemini_adapter import GeminiAdapter
from app.adapters.ollama_adapter import OllamaAdapter

# Initialize FastAPI app
app = FastAPI(
    title="LLM Guardrails & Governance API",
    description="Plug-and-play guardrails for LLM/SLM usage",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
pii_detector = PIIDetector()
prompt_guard = PromptGuard()
output_validator = OutputValidator()

# Initialize LLM adapters
openai_adapter = OpenAIAdapter()
gemini_adapter = GeminiAdapter()
ollama_adapter = OllamaAdapter()

# Load policies
def load_policies():
    """Load policies from JSON file"""
    try:
        with open("config/policies.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"default": {}}

policies = load_policies()

# In-memory storage (replace with database in production)
audit_logs = []
request_count = 0
start_time = time.time()


# API Key authentication
async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Verify API key"""
    expected_key = os.getenv("API_KEY", "dev-key-12345")
    if x_api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "LLM Guardrails & Governance API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": time.time() - start_time
    }


@app.post("/api/llm/chat", response_model=LLMResponse)
async def llm_chat(request: LLMRequest, api_key: str = Depends(verify_api_key)):
    """
    Send chat request through guardrails
    
    This endpoint:
    1. Detects and masks PII in input
    2. Checks for prompt injection
    3. Sends request to LLM provider
    4. Validates output
    5. Logs everything for audit
    """
    global request_count
    request_count += 1
    
    request_id = str(uuid.uuid4())
    start_time_req = time.time()
    
    # Get policy
    policy = policies.get(request.policy_id, policies.get("default", {}))
    if not policy:
        raise HTTPException(status_code=404, detail=f"Policy '{request.policy_id}' not found")
    
    violations = []
    guardrails_applied = {}
    
    # Combine messages into single text for analysis
    input_text = " ".join([msg.content for msg in request.messages])
    
    # Step 1: PII Detection and Masking
    pii_config = policy.get("pii_masking", {})
    pii_result = pii_detector.analyze_text(input_text, pii_config)
    guardrails_applied["pii_masking"] = {
        "enabled": pii_config.get("enabled", False),
        "pii_detected": len(pii_result["pii_detected"]),
        "entities_found": [p["entity_type"] for p in pii_result["pii_detected"]]
    }
    
    # Mask PII in messages
    if pii_result["has_pii"]:
        masked_messages = []
        for msg in request.messages:
            masked_content, _ = pii_detector.mask_pii(
                msg.content,
                pii_config.get("entities", []),
                pii_config.get("mask_char", "*"),
                pii_config.get("keep_first", 2),
                pii_config.get("keep_last", 2)
            )
            masked_messages.append({
                "role": msg.role,
                "content": masked_content
            })
    else:
        masked_messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
    
    # Step 2: Prompt Injection Detection
    prompt_config = policy.get("prompt_injection", {})
    prompt_result = prompt_guard.analyze_prompt(input_text, prompt_config)
    guardrails_applied["prompt_injection"] = {
        "enabled": prompt_config.get("enabled", False),
        "detected": prompt_result["is_injection"],
        "confidence": prompt_result["confidence_score"]
    }
    
    if prompt_result["should_block"]:
        violations.append("Prompt injection detected")
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Prompt injection detected",
                "patterns": prompt_result["detected_patterns"],
                "request_id": request_id
            }
        )
    
    # Step 3: Call LLM Provider
    try:
        if request.provider == "openai":
            adapter = openai_adapter
        elif request.provider == "gemini":
            adapter = gemini_adapter
        elif request.provider == "ollama":
            adapter = ollama_adapter
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported provider: {request.provider}")
        
        llm_response = await adapter.chat_completion(
            model=request.model,
            messages=masked_messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        output_text = llm_response["content"]
        usage = llm_response["usage"]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM provider error: {str(e)}")
    
    # Step 4: Output Validation
    validation_config = policy.get("output_validation", {})
    validation_result = output_validator.analyze_output(output_text, validation_config)
    guardrails_applied["output_validation"] = {
        "enabled": validation_config.get("enabled", False),
        "is_valid": validation_result["is_valid"],
        "violations": validation_result["violations"]
    }
    
    if validation_result["should_block"]:
        violations.extend(validation_result["violations"])
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Output validation failed",
                "violations": validation_result["violations"],
                "request_id": request_id
            }
        )
    
    # Step 5: Audit Logging
    latency_ms = (time.time() - start_time_req) * 1000
    
    audit_log = {
        "id": request_id,
        "timestamp": datetime.utcnow().isoformat(),
        "request_id": request_id,
        "provider": request.provider,
        "model": request.model,
        "policy_id": request.policy_id,
        "input_text": input_text[:500],  # Truncate for storage
        "output_text": output_text[:500],
        "pii_detected": pii_result["pii_detected"],
        "violations": violations,
        "latency_ms": latency_ms,
        "tokens_used": usage["total_tokens"],
        "status": "success" if not violations else "blocked"
    }
    
    audit_logs.append(audit_log)
    
    # Return response
    return LLMResponse(
        content=output_text,
        provider=request.provider,
        model=request.model,
        usage=usage,
        guardrails_applied=guardrails_applied,
        violations=violations,
        request_id=request_id
    )


@app.get("/api/policies")
def list_policies():
    """List all policies"""
    return {
        "policies": [
            {
                "id": policy_id,
                "name": policy.get("name", ""),
                "description": policy.get("description", ""),
                "enabled": policy.get("enabled", True)
            }
            for policy_id, policy in policies.items()
        ]
    }


@app.get("/api/policies/{policy_id}")
def get_policy(policy_id: str):
    """Get policy details"""
    if policy_id not in policies:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    return {
        "id": policy_id,
        **policies[policy_id]
    }


@app.post("/api/policies")
def create_policy(policy: PolicyCreateRequest, api_key: str = Depends(verify_api_key)):
    """Create new policy"""
    policy_id = policy.name.lower().replace(" ", "_")
    
    if policy_id in policies:
        raise HTTPException(status_code=400, detail="Policy already exists")
    
    policies[policy_id] = policy.dict()
    
    # Save to file
    with open("config/policies.json", "w") as f:
        json.dump(policies, f, indent=2)
    
    return {
        "id": policy_id,
        "message": "Policy created successfully"
    }


@app.get("/api/audit/logs")
def get_audit_logs(
    limit: int = 100,
    offset: int = 0,
    policy_id: Optional[str] = None,
    has_violations: Optional[bool] = None
):
    """Get audit logs"""
    filtered_logs = audit_logs
    
    # Apply filters
    if policy_id:
        filtered_logs = [log for log in filtered_logs if log.get("policy_id") == policy_id]
    
    if has_violations is not None:
        filtered_logs = [
            log for log in filtered_logs 
            if (len(log.get("violations", [])) > 0) == has_violations
        ]
    
    # Pagination
    paginated_logs = filtered_logs[offset:offset + limit]
    
    return {
        "total": len(filtered_logs),
        "limit": limit,
        "offset": offset,
        "logs": paginated_logs
    }


@app.get("/api/audit/stats")
def get_audit_stats():
    """Get usage statistics"""
    total_requests = len(audit_logs)
    total_violations = sum(1 for log in audit_logs if log.get("violations"))
    total_pii_detected = sum(1 for log in audit_logs if log.get("pii_detected"))
    
    # Calculate average latency
    latencies = [log.get("latency_ms", 0) for log in audit_logs]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    
    # Provider breakdown
    provider_counts = {}
    for log in audit_logs:
        provider = log.get("provider", "unknown")
        provider_counts[provider] = provider_counts.get(provider, 0) + 1
    
    return {
        "total_requests": total_requests,
        "total_violations": total_violations,
        "total_pii_detected": total_pii_detected,
        "average_latency_ms": round(avg_latency, 2),
        "provider_breakdown": provider_counts,
        "violation_rate": round(total_violations / total_requests * 100, 2) if total_requests > 0 else 0
    }


@app.get("/api/status", response_model=SystemStatus)
def get_system_status():
    """Get system status"""
    return SystemStatus(
        status="running",
        version="1.0.0",
        uptime_seconds=time.time() - start_time,
        total_requests=request_count,
        active_policies=len(policies),
        database_connected=True,  # Placeholder
        redis_connected=True  # Placeholder
    )


if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("🛡️  LLM Guardrails & Governance API")
    print("="*60)
    print("\n🚀 Starting server on http://localhost:8000")
    print("📚 API docs: http://localhost:8000/docs")
    print("🔒 Guardrails enabled:")
    print("   ✓ PII Masking")
    print("   ✓ Prompt Injection Detection")
    print("   ✓ Output Validation")
    print("   ✓ Audit Logging")
    print("\n📡 LLM Providers:")
    print(f"   {'✓' if openai_adapter.is_available() else '✗'} OpenAI")
    print(f"   {'✓' if gemini_adapter.is_available() else '✗'} Google Gemini")
    print(f"   {'✓' if ollama_adapter else '✗'} Ollama (local)")
    if not openai_adapter.is_available() and not gemini_adapter.is_available():
        print("\n⚠️  Warning: No LLM providers configured!")
        print("   Add API keys to .env file to enable providers")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
