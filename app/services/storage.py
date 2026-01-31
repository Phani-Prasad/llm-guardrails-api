"""
Storage Service - File-based persistence
Simple alternative to PostgreSQL for development/small deployments
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


class FileStorage:
    """File-based storage for audit logs"""
    
    def __init__(self, storage_dir: str = "data"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        self.logs_file = self.storage_dir / "audit_logs.jsonl"
        self.stats_file = self.storage_dir / "stats.json"
        
        # Initialize files if they don't exist
        if not self.logs_file.exists():
            self.logs_file.touch()
        
        if not self.stats_file.exists():
            self._save_stats({"total_requests": 0})
    
    def save_log(self, log: Dict[str, Any]) -> None:
        """
        Save audit log to file (JSONL format - one JSON per line)
        
        Args:
            log: Audit log dictionary
        """
        with open(self.logs_file, 'a') as f:
            f.write(json.dumps(log) + '\n')
    
    def get_logs(
        self, 
        limit: int = 100, 
        offset: int = 0,
        policy_id: Optional[str] = None,
        has_violations: Optional[bool] = None
    ) -> tuple[List[Dict[str, Any]], int]:
        """
        Retrieve audit logs with filtering
        
        Args:
            limit: Maximum number of logs to return
            offset: Number of logs to skip
            policy_id: Filter by policy ID
            has_violations: Filter by violation status
            
        Returns:
            Tuple of (logs, total_count)
        """
        logs = []
        
        if not self.logs_file.exists():
            return [], 0
        
        # Read all logs
        with open(self.logs_file, 'r') as f:
            for line in f:
                if line.strip():
                    try:
                        log = json.loads(line)
                        logs.append(log)
                    except json.JSONDecodeError:
                        continue
        
        # Apply filters
        filtered_logs = logs
        
        if policy_id:
            filtered_logs = [log for log in filtered_logs if log.get("policy_id") == policy_id]
        
        if has_violations is not None:
            filtered_logs = [
                log for log in filtered_logs 
                if (len(log.get("violations", [])) > 0) == has_violations
            ]
        
        total = len(filtered_logs)
        
        # Apply pagination
        paginated = filtered_logs[offset:offset + limit]
        
        return paginated, total
    
    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics"""
        if not self.stats_file.exists():
            return {"total_requests": 0}
        
        with open(self.stats_file, 'r') as f:
            return json.load(f)
    
    def update_stats(self, increment: int = 1) -> None:
        """Update request count"""
        stats = self.get_stats()
        stats["total_requests"] = stats.get("total_requests", 0) + increment
        stats["last_updated"] = datetime.utcnow().isoformat()
        self._save_stats(stats)
    
    def _save_stats(self, stats: Dict[str, Any]) -> None:
        """Save statistics to file"""
        with open(self.stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
    
    def calculate_stats(self) -> Dict[str, Any]:
        """Calculate statistics from logs"""
        logs, total = self.get_logs(limit=999999)  # Get all logs
        
        if not logs:
            return {
                "total_requests": 0,
                "total_violations": 0,
                "total_pii_detected": 0,
                "average_latency_ms": 0,
                "provider_breakdown": {},
                "violation_rate": 0
            }
        
        total_violations = sum(1 for log in logs if log.get("violations"))
        total_pii_detected = sum(1 for log in logs if log.get("pii_detected"))
        
        # Calculate average latency
        latencies = [log.get("latency_ms", 0) for log in logs]
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        
        # Provider breakdown
        provider_counts = {}
        for log in logs:
            provider = log.get("provider", "unknown")
            provider_counts[provider] = provider_counts.get(provider, 0) + 1
        
        return {
            "total_requests": len(logs),
            "total_violations": total_violations,
            "total_pii_detected": total_pii_detected,
            "average_latency_ms": round(avg_latency, 2),
            "provider_breakdown": provider_counts,
            "violation_rate": round(total_violations / len(logs) * 100, 2) if logs else 0
        }
    
    def clear_old_logs(self, days: int = 90) -> int:
        """
        Clear logs older than specified days
        
        Args:
            days: Number of days to retain
            
        Returns:
            Number of logs deleted
        """
        from datetime import timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        logs, _ = self.get_logs(limit=999999)
        
        kept_logs = []
        deleted_count = 0
        
        for log in logs:
            log_date = datetime.fromisoformat(log.get("timestamp", ""))
            if log_date >= cutoff_date:
                kept_logs.append(log)
            else:
                deleted_count += 1
        
        # Rewrite file with kept logs
        with open(self.logs_file, 'w') as f:
            for log in kept_logs:
                f.write(json.dumps(log) + '\n')
        
        return deleted_count


class InMemoryStorage:
    """In-memory storage (original implementation)"""
    
    def __init__(self):
        self.logs = []
        self.request_count = 0
    
    def save_log(self, log: Dict[str, Any]) -> None:
        """Save log to memory"""
        self.logs.append(log)
        self.request_count += 1
    
    def get_logs(
        self, 
        limit: int = 100, 
        offset: int = 0,
        policy_id: Optional[str] = None,
        has_violations: Optional[bool] = None
    ) -> tuple[List[Dict[str, Any]], int]:
        """Get logs from memory"""
        filtered_logs = self.logs
        
        if policy_id:
            filtered_logs = [log for log in filtered_logs if log.get("policy_id") == policy_id]
        
        if has_violations is not None:
            filtered_logs = [
                log for log in filtered_logs 
                if (len(log.get("violations", [])) > 0) == has_violations
            ]
        
        total = len(filtered_logs)
        paginated = filtered_logs[offset:offset + limit]
        
        return paginated, total
    
    def calculate_stats(self) -> Dict[str, Any]:
        """Calculate statistics"""
        if not self.logs:
            return {
                "total_requests": 0,
                "total_violations": 0,
                "total_pii_detected": 0,
                "average_latency_ms": 0,
                "provider_breakdown": {},
                "violation_rate": 0
            }
        
        total_violations = sum(1 for log in self.logs if log.get("violations"))
        total_pii_detected = sum(1 for log in self.logs if log.get("pii_detected"))
        
        latencies = [log.get("latency_ms", 0) for log in self.logs]
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        
        provider_counts = {}
        for log in self.logs:
            provider = log.get("provider", "unknown")
            provider_counts[provider] = provider_counts.get(provider, 0) + 1
        
        return {
            "total_requests": len(self.logs),
            "total_violations": total_violations,
            "total_pii_detected": total_pii_detected,
            "average_latency_ms": round(avg_latency, 2),
            "provider_breakdown": provider_counts,
            "violation_rate": round(total_violations / len(self.logs) * 100, 2)
        }


# Factory function to create storage based on configuration
def create_storage(storage_type: str = "file") -> Any:
    """
    Create storage instance based on type
    
    Args:
        storage_type: "memory", "file", or "postgres"
        
    Returns:
        Storage instance
    """
    if storage_type == "memory":
        return InMemoryStorage()
    elif storage_type == "file":
        return FileStorage()
    else:
        raise ValueError(f"Unsupported storage type: {storage_type}")
