"""
Priority-based input queue implementing SELECTNEXT from Algorithm 1.

score(I) = α * depth_score + β * novelty_score + γ * safety_score
"""

from __future__ import annotations
import heapq
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("foresight.core.priority_queue")


@dataclass(order=True)
class PrioritizedInput:
    priority: float
    input_data: Any = field(compare=False)
    metadata: Dict[str, Any] = field(default_factory=dict, compare=False)


class PriorityInputQueue:
    """Priority queue implementing SELECTNEXT with α, β, γ weights."""

    def __init__(self, alpha: float = 0.3, beta: float = 0.3, gamma: float = 0.4):
        assert abs(alpha + beta + gamma - 1.0) < 1e-6, f"Weights must sum to 1.0, got {alpha+beta+gamma}"
        self.alpha, self.beta, self.gamma = alpha, beta, gamma
        self._heap: List[PrioritizedInput] = []
        self._covered_branches: Set[str] = set()
        self._safety_critical_branches: Set[str] = set()
        self._max_depth: int = 1

    def set_safety_critical_branches(self, branches: Set[str]):
        self._safety_critical_branches = branches
        logger.info(f"Registered {len(branches)} safety-critical branches")

    def update_coverage(self, branch_ids: Set[str]):
        self._covered_branches.update(branch_ids)

    def _compute_priority(self, metadata: Dict[str, Any]) -> float:
        depth = metadata.get("depth", 0)
        target_branches = metadata.get("target_branches", set())
        negated_branch = metadata.get("negated_branch", "")

        self._max_depth = max(self._max_depth, depth)
        depth_score = depth / self._max_depth if self._max_depth > 0 else 0.0

        if target_branches:
            novel = target_branches - self._covered_branches
            novelty_score = len(novel) / len(target_branches)
        else:
            novelty_score = 1.0

        if negated_branch in self._safety_critical_branches:
            safety_score = 1.0
        elif target_branches & self._safety_critical_branches:
            safety_score = 0.5
        else:
            safety_score = 0.0

        return self.alpha * depth_score + self.beta * novelty_score + self.gamma * safety_score

    def push(self, input_data: Any, metadata: Optional[Dict[str, Any]] = None):
        metadata = metadata or {}
        priority = self._compute_priority(metadata)
        heapq.heappush(self._heap, PrioritizedInput(priority=-priority, input_data=input_data, metadata=metadata))

    def pop(self) -> Any:
        if not self._heap: raise IndexError("Queue is empty")
        return heapq.heappop(self._heap).input_data

    def is_empty(self) -> bool: return len(self._heap) == 0
    def __len__(self) -> int: return len(self._heap)
    def clear(self): self._heap.clear()
