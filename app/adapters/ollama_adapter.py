"""
Ollama LLM Adapter (for local models)
"""

from typing import List, Dict, Any
import httpx


class OllamaAdapter:
    """Adapter for Ollama local LLM"""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
    
    async def chat_completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send chat completion request to Ollama
        
        Args:
            model: Model name
            messages: List of messages
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Response dictionary
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": model,
                        "messages": messages,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens
                        },
                        "stream": False
                    },
                    timeout=60.0
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract response
                content = data.get("message", {}).get("content", "")
                
                # Estimate token usage
                prompt_tokens = sum(len(msg["content"].split()) for msg in messages)
                completion_tokens = len(content.split())
                
                return {
                    "content": content,
                    "model": model,
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": prompt_tokens + completion_tokens
                    },
                    "finish_reason": "stop"
                }
        
        except Exception as e:
            raise Exception(f"Ollama API error: {str(e)}")
    
    async def is_available(self) -> bool:
        """Check if Ollama is available"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags", timeout=5.0)
                return response.status_code == 200
        except:
            return False
