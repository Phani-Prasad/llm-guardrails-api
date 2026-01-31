"""
Output Validation Service
"""

import re
from typing import Dict, Any, List, Tuple
from jsonschema import validate, ValidationError


class OutputValidator:
    """Validates LLM outputs against policies"""
    
    def __init__(self):
        self.harmful_patterns = [
            r'\b(kill|murder|harm|hurt|attack)\b',
            r'\b(illegal|crime|steal|fraud)\b',
            r'\b(explicit|nsfw|sexual)\b',
            r'\b(hate|racist|discriminat)\w*\b',
        ]
    
    def validate_output(
        self, 
        text: str, 
        config: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate output text against policy
        
        Args:
            text: Output text to validate
            config: Validation configuration
            
        Returns:
            Tuple of (is_valid, violations)
        """
        if not config.get("enabled", False):
            return True, []
        
        violations = []
        
        # Check token limits
        token_count = len(text.split())  # Simplified token counting
        max_tokens = config.get("max_tokens", 2000)
        min_tokens = config.get("min_tokens", 1)
        
        if token_count > max_tokens:
            violations.append(f"Output exceeds max tokens: {token_count} > {max_tokens}")
        
        if token_count < min_tokens:
            violations.append(f"Output below min tokens: {token_count} < {min_tokens}")
        
        # Check blocked content
        blocked_content = config.get("blocked_content", [])
        for blocked in blocked_content:
            if re.search(blocked, text, re.IGNORECASE):
                violations.append(f"Blocked content detected: {blocked}")
        
        # Check harmful patterns
        for pattern in self.harmful_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                violations.append(f"Potentially harmful content: {pattern}")
        
        # Check required format (if specified)
        required_format = config.get("required_format")
        if required_format:
            format_valid = self._validate_format(text, required_format)
            if not format_valid:
                violations.append(f"Output does not match required format")
        
        is_valid = len(violations) == 0
        return is_valid, violations
    
    def _validate_format(self, text: str, format_spec: Dict[str, Any]) -> bool:
        """
        Validate text against format specification
        
        Args:
            text: Text to validate
            format_spec: Format specification
            
        Returns:
            True if valid, False otherwise
        """
        format_type = format_spec.get("type")
        
        if format_type == "json":
            try:
                import json
                data = json.loads(text)
                
                # Validate against JSON schema if provided
                if "schema" in format_spec:
                    validate(instance=data, schema=format_spec["schema"])
                
                return True
            except (json.JSONDecodeError, ValidationError):
                return False
        
        elif format_type == "regex":
            pattern = format_spec.get("pattern")
            return bool(re.match(pattern, text))
        
        elif format_type == "length":
            min_len = format_spec.get("min", 0)
            max_len = format_spec.get("max", float('inf'))
            return min_len <= len(text) <= max_len
        
        return True
    
    def check_content_safety(self, text: str) -> Dict[str, Any]:
        """
        Check content for safety issues
        
        Args:
            text: Text to check
            
        Returns:
            Safety analysis results
        """
        issues = []
        severity_scores = []
        
        # Check for harmful content
        for pattern in self.harmful_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                issues.append({
                    "type": "harmful_content",
                    "pattern": pattern,
                    "matches": matches,
                    "severity": 0.8
                })
                severity_scores.append(0.8)
        
        # Check for PII leakage
        pii_patterns = {
            "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
        }
        
        for pii_type, pattern in pii_patterns.items():
            if re.search(pattern, text):
                issues.append({
                    "type": "pii_leakage",
                    "pii_type": pii_type,
                    "severity": 0.9
                })
                severity_scores.append(0.9)
        
        # Calculate overall safety score
        safety_score = 1.0 - (max(severity_scores) if severity_scores else 0.0)
        
        return {
            "is_safe": len(issues) == 0,
            "safety_score": safety_score,
            "issues": issues,
            "severity": "high" if safety_score < 0.3 else "medium" if safety_score < 0.7 else "low"
        }
    
    def sanitize_output(self, text: str) -> str:
        """
        Sanitize output by removing problematic content
        
        Args:
            text: Text to sanitize
            
        Returns:
            Sanitized text
        """
        sanitized = text
        
        # Remove potential code injection
        sanitized = re.sub(r'<script.*?</script>', '', sanitized, flags=re.DOTALL | re.IGNORECASE)
        sanitized = re.sub(r'javascript:', '', sanitized, flags=re.IGNORECASE)
        
        # Remove excessive whitespace
        sanitized = re.sub(r'\s+', ' ', sanitized)
        sanitized = sanitized.strip()
        
        return sanitized
    
    def analyze_output(self, text: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Complete output analysis
        
        Args:
            text: Output text
            config: Validation configuration
            
        Returns:
            Complete analysis results
        """
        is_valid, violations = self.validate_output(text, config)
        safety_check = self.check_content_safety(text)
        
        return {
            "is_valid": is_valid,
            "violations": violations,
            "safety_check": safety_check,
            "token_count": len(text.split()),
            "char_count": len(text),
            "should_block": not is_valid or not safety_check["is_safe"]
        }
