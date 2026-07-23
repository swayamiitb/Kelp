"""
Kelp Usage Tracker
==================
Tracks Token Usage and Costs for LLM interactions.
"""
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import sys

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config.settings import OUTPUT_DIR, BASE_DIR

class UsageTracker:
    """
    Tracks and persists LLM usage statistics.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(UsageTracker, cls).__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        """Initialize the tracker"""
        self.log_dir = BASE_DIR / "logs"
        self.log_dir.mkdir(exist_ok=True)
        self.usage_file = self.log_dir / "usage.json"
        
        # Default limits
        self.limits = {
            "daily_tokens": 1000000,
            "monthly_budget_usd": 50.0
        }
        
        # Costs (per 1k tokens) - Estimated for local/cloud mix
        self.costs = {
            "janus-pro-7b": {"input": 0.00, "output": 0.00}, # Local is free
            "qwen2.5:7b": {"input": 0.00, "output": 0.00},   # Local is free
            "gpt-4": {"input": 0.03, "output": 0.06},        # Example
            "default": {"input": 0.00, "output": 0.00}
        }
        
        self._load_usage()
        
    def _load_usage(self):
        """Load usage history"""
        if self.usage_file.exists():
            try:
                with open(self.usage_file, 'r') as f:
                    self.usage_data = json.load(f)
            except Exception:
                self.usage_data = {"bsessions": [], "total_tokens": 0}
        else:
            self.usage_data = {"sessions": [], "total_tokens": 0}
            
    def _save_usage(self):
        """Save usage history"""
        try:
            with open(self.usage_file, 'w') as f:
                json.dump(self.usage_data, f, indent=2)
        except Exception as e:
            print(f"Failed to save usage data: {e}")

    def track(self, model: str, input_tokens: int, output_tokens: int, latency_ms: float = 0):
        """Record a usage event"""
        
        cost_config = self.costs.get(model, self.costs["default"])
        curr_cost = (input_tokens / 1000 * cost_config["input"]) + (output_tokens / 1000 * cost_config["output"])
        
        event = {
            "timestamp": datetime.now().isoformat(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "latency_ms": latency_ms,
            "cost_usd": curr_cost
        }
        
        # Update aggregate
        self.usage_data["total_tokens"] = self.usage_data.get("total_tokens", 0) + event["total_tokens"]
        
        # Add to history (keep last 1000 events)
        if "history" not in self.usage_data:
            self.usage_data["history"] = []
            
        self.usage_data["history"].append(event)
        if len(self.usage_data["history"]) > 1000:
            self.usage_data["history"] = self.usage_data["history"][-1000:]
            
        self._save_usage()
        
    def get_stats(self) -> Dict[str, Any]:
        """Get current usage stats"""
        history = self.usage_data.get("history", [])
        total_tokens = self.usage_data.get("total_tokens", 0)
        
        # Calculate daily usage
        today = datetime.now().date().isoformat()
        daily_tokens = sum(e["total_tokens"] for e in history if e["timestamp"].startswith(today))
        
        # Calculate models used
        models_used = {}
        for e in history:
            m = e["model"]
            models_used[m] = models_used.get(m, 0) + e["total_tokens"]
            
        return {
            "total_tokens_all_time": total_tokens,
            "daily_tokens": daily_tokens,
            "limit_daily": self.limits["daily_tokens"],
            "remaining_daily": max(0, self.limits["daily_tokens"] - daily_tokens),
            "usage_percent": (daily_tokens / self.limits["daily_tokens"]) * 100 if self.limits["daily_tokens"] > 0 else 0,
            "models_breakdown": models_used,
            "recent_events": history[-10:]
        }
        
# Global instance
tracker = UsageTracker()
