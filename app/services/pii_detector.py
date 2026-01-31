"""
PII Detection and Masking Service using Presidio and spaCy
"""

import re
from typing import List, Dict, Any
from app.models.schemas import PIIDetection


class PIIDetector:
    """Detects and masks PII in text"""
    
    def __init__(self):
        # Initialize with regex patterns (simplified version)
        # In production, use Presidio for better accuracy
        self.patterns = {
            "EMAIL_ADDRESS": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "PHONE_NUMBER": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            "US_SSN": r'\b\d{3}-\d{2}-\d{4}\b',
            "CREDIT_CARD": r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            "IP_ADDRESS": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        }
    
    def detect_pii(self, text: str, entities: List[str]) -> List[PIIDetection]:
        """
        Detect PII entities in text
        
        Args:
            text: Input text to analyze
            entities: List of entity types to detect
            
        Returns:
            List of PIIDetection objects
        """
        detections = []
        
        for entity_type in entities:
            if entity_type in self.patterns:
                pattern = self.patterns[entity_type]
                matches = re.finditer(pattern, text)
                
                for match in matches:
                    detection = PIIDetection(
                        entity_type=entity_type,
                        text=match.group(),
                        start=match.start(),
                        end=match.end(),
                        score=0.95,  # Confidence score
                        masked_text=self._mask_text(match.group(), entity_type)
                    )
                    detections.append(detection)
        
        return detections
    
    def mask_pii(
        self, 
        text: str, 
        entities: List[str],
        mask_char: str = "*",
        keep_first: int = 2,
        keep_last: int = 2
    ) -> tuple[str, List[PIIDetection]]:
        """
        Mask PII in text
        
        Args:
            text: Input text
            entities: Entity types to mask
            mask_char: Character to use for masking
            keep_first: Number of characters to keep at start
            keep_last: Number of characters to keep at end
            
        Returns:
            Tuple of (masked_text, detections)
        """
        detections = self.detect_pii(text, entities)
        masked_text = text
        
        # Sort detections by position (reverse) to maintain indices
        sorted_detections = sorted(detections, key=lambda x: x.start, reverse=True)
        
        for detection in sorted_detections:
            original = detection.text
            masked = self._mask_text(
                original, 
                detection.entity_type,
                mask_char,
                keep_first,
                keep_last
            )
            
            # Replace in text
            masked_text = (
                masked_text[:detection.start] + 
                masked + 
                masked_text[detection.end:]
            )
            
            detection.masked_text = masked
        
        return masked_text, detections
    
    def _mask_text(
        self, 
        text: str, 
        entity_type: str,
        mask_char: str = "*",
        keep_first: int = 2,
        keep_last: int = 2
    ) -> str:
        """Mask a piece of text"""
        if len(text) <= (keep_first + keep_last):
            return mask_char * len(text)
        
        if entity_type == "EMAIL_ADDRESS":
            # Special handling for emails
            parts = text.split('@')
            if len(parts) == 2:
                username = parts[0]
                domain = parts[1]
                masked_username = (
                    username[:keep_first] + 
                    mask_char * (len(username) - keep_first - keep_last) +
                    username[-keep_last:] if len(username) > (keep_first + keep_last)
                    else mask_char * len(username)
                )
                return f"{masked_username}@{domain}"
        
        # Default masking
        return (
            text[:keep_first] + 
            mask_char * (len(text) - keep_first - keep_last) +
            text[-keep_last:]
        )
    
    def analyze_text(self, text: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze text for PII based on configuration
        
        Args:
            text: Input text
            config: PII masking configuration
            
        Returns:
            Dictionary with analysis results
        """
        if not config.get("enabled", False):
            return {
                "pii_detected": [],
                "masked_text": text,
                "has_pii": False
            }
        
        entities = config.get("entities", [])
        mask_char = config.get("mask_char", "*")
        keep_first = config.get("keep_first", 2)
        keep_last = config.get("keep_last", 2)
        
        masked_text, detections = self.mask_pii(
            text, entities, mask_char, keep_first, keep_last
        )
        
        return {
            "pii_detected": [d.dict() for d in detections],
            "masked_text": masked_text,
            "has_pii": len(detections) > 0
        }
