"""Claude token cost management with caching."""

import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

# Pricing data (as of May 2025)
# Format: model_name -> {"input_per_mtok": cost, "output_per_mtok": cost}
CLAUDE_PRICING = {
    "claude-opus-4-7": {
        "input_per_mtok": 15.0,
        "output_per_mtok": 45.0,
        "description": "Opus 4.7 - Most capable",
    },
    "claude-sonnet-4-6": {
        "input_per_mtok": 3.0,
        "output_per_mtok": 15.0,
        "description": "Sonnet 4.6 - Balanced",
    },
    "claude-haiku-4-5": {
        "input_per_mtok": 0.80,
        "output_per_mtok": 4.0,
        "description": "Haiku 4.5 - Fast & cheap",
    },
}


class CostCache:
    """Manages token cost caching with optional persistence to file."""

    def __init__(self, cache_file: Optional[str] = None):
        """Initialize cost cache.

        Args:
            cache_file: Optional path to persist cache to disk (e.g., '.claude/pricing_cache.json')
        """
        self.cache_file = Path(cache_file) if cache_file else None
        self._cache: Dict[str, Any] = {}
        self._load_cache()

    def _load_cache(self) -> None:
        """Load cache from file if it exists."""
        if self.cache_file and self.cache_file.exists():
            try:
                with open(self.cache_file) as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    def _save_cache(self) -> None:
        """Save cache to file if path is configured."""
        if self.cache_file:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_file, "w") as f:
                json.dump(self._cache, f, indent=2)

    def get_costs(self, model: str) -> Dict[str, float]:
        """Get input/output costs for a model.

        Args:
            model: Model name (e.g., 'claude-opus-4-7')

        Returns:
            Dict with 'input_per_mtok' and 'output_per_mtok' keys

        Raises:
            ValueError: If model not found
        """
        if model in self._cache:
            return self._cache[model]

        if model not in CLAUDE_PRICING:
            raise ValueError(
                f"Unknown model: {model}. Available: {list(CLAUDE_PRICING.keys())}"
            )

        costs = {
            "input_per_mtok": CLAUDE_PRICING[model]["input_per_mtok"],
            "output_per_mtok": CLAUDE_PRICING[model]["output_per_mtok"],
        }
        self._cache[model] = costs
        self._save_cache()
        return costs

    def get_all_models(self) -> Dict[str, Dict[str, Any]]:
        """Get pricing for all available models."""
        return CLAUDE_PRICING

    def calculate_cost(
        self, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        """Calculate total cost for API call.

        Args:
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Total cost in USD
        """
        costs = self.get_costs(model)
        input_cost = (input_tokens / 1_000_000) * costs["input_per_mtok"]
        output_cost = (output_tokens / 1_000_000) * costs["output_per_mtok"]
        return input_cost + output_cost

    def calculate_batch_cost(self, calls: list[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate total cost for multiple API calls.

        Args:
            calls: List of dicts with 'model', 'input_tokens', 'output_tokens'

        Returns:
            Dict with total_cost, breakdown by model, and per-call costs
        """
        total_cost = 0.0
        model_breakdown: Dict[str, Dict[str, float]] = {}
        per_call_costs = []

        for call in calls:
            model = call["model"]
            input_tokens = call["input_tokens"]
            output_tokens = call["output_tokens"]

            cost = self.calculate_cost(model, input_tokens, output_tokens)
            total_cost += cost
            per_call_costs.append(
                {
                    "model": model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "cost": cost,
                }
            )

            if model not in model_breakdown:
                model_breakdown[model] = {"calls": 0, "total_cost": 0.0}
            model_breakdown[model]["calls"] += 1
            model_breakdown[model]["total_cost"] += cost

        return {
            "total_cost": total_cost,
            "model_breakdown": model_breakdown,
            "per_call_costs": per_call_costs,
            "timestamp": datetime.now().isoformat(),
        }


# Global cache instance (used across notebooks)
_default_cache: Optional[CostCache] = None


def get_cache(cache_file: Optional[str] = None) -> CostCache:
    """Get or create the default cache instance.

    Args:
        cache_file: Optional path to persist cache (only used on first call)

    Returns:
        CostCache instance
    """
    global _default_cache
    if _default_cache is None:
        _default_cache = CostCache(cache_file)
    return _default_cache


def get_costs(model: str) -> Dict[str, float]:
    """Get input/output costs for a model (using default cache).

    Args:
        model: Model name

    Returns:
        Dict with 'input_per_mtok' and 'output_per_mtok'
    """
    return get_cache().get_costs(model)


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost for an API call (using default cache).

    Args:
        model: Model name
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens

    Returns:
        Cost in USD
    """
    return get_cache().calculate_cost(model, input_tokens, output_tokens)


# Example usage (for testing)
if __name__ == "__main__":
    # Single call
    cost = calculate_cost("claude-opus-4-7", 1000, 500)
    print(f"Single call cost: ${cost:.4f}")

    # Batch analysis
    cache = get_cache()
    calls = [
        {"model": "claude-haiku-4-5", "input_tokens": 100, "output_tokens": 50},
        {"model": "claude-opus-4-7", "input_tokens": 2000, "output_tokens": 1000},
        {"model": "claude-sonnet-4-6", "input_tokens": 500, "output_tokens": 250},
    ]
    results = cache.calculate_batch_cost(calls)
    print(f"\nBatch cost analysis:\n{json.dumps(results, indent=2)}")

    # All models
    print("\nAvailable models:")
    for model, pricing in cache.get_all_models().items():
        print(f"  {model}: ${pricing['input_per_mtok']}/M input, ${pricing['output_per_mtok']}/M output")
