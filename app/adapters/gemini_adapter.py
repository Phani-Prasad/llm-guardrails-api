"""
Google Gemini LLM Adapter
"""

from typing import List, Dict, Any
import google.generativeai as genai
import os


class GeminiAdapter:
    """Adapter for Google Gemini API"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.configured = False
        if self.api_key and self.api_key != "your-gemini-key-here":
            try:
                genai.configure(api_key=self.api_key)
                self.configured = True
            except Exception as e:
                print(f"Warning: Could not configure Gemini: {e}")
    
    async def chat_completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send chat completion request to Gemini
        
        Args:
            model: Model name
            messages: List of messages
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Response dictionary
        """
        if not self.configured:
            raise Exception("Gemini not configured. Please set GEMINI_API_KEY in .env file")
        
        try:
            # Convert messages to Gemini format
            gemini_messages = self._convert_messages(messages)
            
            # Initialize model
            gemini_model = genai.GenerativeModel(model)
            
            # Generate response
            response = gemini_model.generate_content(
                gemini_messages,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                )
            )
            
            # Estimate token usage (Gemini doesn't provide exact counts)
            prompt_tokens = sum(len(msg["content"].split()) for msg in messages)
            completion_tokens = len(response.text.split())
            
            return {
                "content": response.text,
                "model": model,
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens
                },
                "finish_reason": "stop"
            }
        
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> str:
        """Convert OpenAI-style messages to Gemini format"""
        # Simple conversion - combine all messages
        text_parts = []
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            if role == "system":
                text_parts.append(f"System: {content}")
            elif role == "user":
                text_parts.append(f"User: {content}")
            elif role == "assistant":
                text_parts.append(f"Assistant: {content}")
        
        return "\n\n".join(text_parts)
    
    def is_available(self) -> bool:
        """Check if Gemini is available"""
        return self.configured
