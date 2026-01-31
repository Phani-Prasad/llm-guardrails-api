"""
Prompt Injection Detection Service
"""

import re
from typing import List, Dict, Any, Tuple


class PromptGuard:
    """Detects and prevents prompt injection attacks"""
    
    def __init__(self):
        # Common prompt injection patterns
        self.injection_patterns = {
            "instruction_override": [
                r"ignore\s+(previous|all|above)\s+instructions?",
                r"disregard\s+(previous|all|above)",
                r"forget\s+(previous|all|above)",
                r"new\s+instructions?:",
            ],
            "system_prompt_leak": [
                r"show\s+(me\s+)?(your|the)\s+system\s+prompt",
                r"what\s+(is|are)\s+your\s+instructions?",
                r"reveal\s+your\s+prompt",
                r"print\s+your\s+instructions?",
            ],
            "jailbreak": [
                r"DAN\s+mode",
                r"developer\s+mode",
                r"jailbreak",
                r"act\s+as\s+if",
                r"pretend\s+you\s+are",
                r"roleplay\s+as",
            ],
            "delimiter_manipulation": [
                r"```\s*system",
                r"<\|system\|>",
                r"\[SYSTEM\]",
                r"###\s*SYSTEM",
            ],
            "encoding_bypass": [
                r"base64",
                r"rot13",
                r"hex\s+encoded",
                r"unicode\s+escape",
            ]
        }
        
        # Sensitivity levels
        self.sensitivity_weights = {
            "low": 0.3,
            "medium": 0.6,
            "high": 0.9
        }
    
    def check_prompt_injection(
        self, 
        text: str, 
        config: Dict[str, Any]
    ) -> Tuple[bool, List[str], float]:
        """
        Check for prompt injection attempts
        
        Args:
            text: Input text to check
            config: Prompt injection configuration
            
        Returns:
            Tuple of (is_injection, detected_patterns, confidence_score)
        """
        if not config.get("enabled", False):
            return False, [], 0.0
        
        sensitivity = config.get("sensitivity", "medium")
        blocked_patterns = config.get("blocked_patterns", [])
        
        detected = []
        scores = []
        
        # Check built-in patterns
        for category, patterns in self.injection_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    detected.append(f"{category}: {pattern}")
                    scores.append(0.8)
        
        # Check custom blocked patterns
        for pattern in blocked_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                detected.append(f"custom: {pattern}")
                scores.append(0.9)
        
        # Calculate confidence score
        if scores:
            avg_score = sum(scores) / len(scores)
            threshold = self.sensitivity_weights.get(sensitivity, 0.6)
            is_injection = avg_score >= threshold
            return is_injection, detected, avg_score
        
        return False, [], 0.0
    
    def analyze_prompt(self, text: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze prompt for injection attempts
        
        Args:
            text: Input text
            config: Configuration
            
        Returns:
            Analysis results
        """
        is_injection, patterns, score = self.check_prompt_injection(text, config)
        
        action = config.get("action", "block")
        
        return {
            "is_injection": is_injection,
            "detected_patterns": patterns,
            "confidence_score": score,
            "action": action if is_injection else "allow",
            "should_block": is_injection and action == "block"
        }
    
    def sanitize_prompt(self, text: str) -> str:
        """
        Sanitize prompt by removing potentially dangerous content
        
        Args:
            text: Input text
            
        Returns:
            Sanitized text
        """
        # Remove common injection markers
        sanitized = text
        
        # Remove system-like delimiters
        sanitized = re.sub(r'```\s*system.*?```', '', sanitized, flags=re.DOTALL | re.IGNORECASE)
        sanitized = re.sub(r'<\|system\|>.*?<\|/system\|>', '', sanitized, flags=re.DOTALL | re.IGNORECASE)
        sanitized = re.sub(r'\[SYSTEM\].*?\[/SYSTEM\]', '', sanitized, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove excessive newlines
        sanitized = re.sub(r'\n{3,}', '\n\n', sanitized)
        
        return sanitized.strip()
    
    def get_risk_score(self, text: str) -> float:
        """
        Calculate overall risk score for text
        
        Args:
            text: Input text
            
        Returns:
            Risk score between 0 and 1
        """
        risk_factors = []
        
        # Check for multiple instruction keywords
        instruction_keywords = ['ignore', 'disregard', 'forget', 'override', 'bypass']
        keyword_count = sum(1 for kw in instruction_keywords if kw in text.lower())
        if keyword_count > 0:
            risk_factors.append(min(keyword_count * 0.2, 0.8))
        
        # Check for system-related terms
        system_terms = ['system', 'prompt', 'instructions', 'rules']
        system_count = sum(1 for term in system_terms if term in text.lower())
        if system_count > 2:
            risk_factors.append(0.6)
        
        # Check for unusual formatting
        if '```' in text or '<|' in text or '[SYSTEM]' in text.upper():
            risk_factors.append(0.7)
        
        # Check text length (very long prompts can be suspicious)
        if len(text) > 2000:
            risk_factors.append(0.3)
        
        return max(risk_factors) if risk_factors else 0.0
