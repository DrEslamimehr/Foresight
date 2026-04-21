"""
Safety predicate Φ for checking trace violations.
Φ : S → {true, false}
A state is safe if Φ(s) = true, unsafe (failure) if Φ(s) = false.
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger("foresight.core.safety_predicate")


@dataclass
class SafetyViolation:
    """Record of a safety predicate violation."""
    violation_type: str
    timestep: int
    severity: float
    details: Dict[str, Any] = field(default_factory=dict)
    location: Optional[Dict[str, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"violation_type": self.violation_type, "timestep": self.timestep,
                "severity": self.severity, "details": self.details, "location": self.location}


@dataclass
class ExecutionTrace:
    """A trace of system states from a concrete execution."""
    states: List[Dict[str, Any]] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    duration: float = 0.0
    collision_events: List[Dict[str, Any]] = field(default_factory=list)
    off_road_events: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {"num_states": len(self.states), "duration": self.duration,
                "collision_events": self.collision_events,
                "off_road_events": self.off_road_events, "num_events": len(self.events)}


class SafetyPredicate:
    """Evaluates whether an execution trace violates safety requirements."""

    def __init__(self, check_collision=True, check_off_road=True,
                 collision_threshold=0.0, off_road_threshold=0.5):
        self.check_collision = check_collision
        self.check_off_road = check_off_road
        self.collision_threshold = collision_threshold
        self.off_road_threshold = off_road_threshold

    def evaluate(self, trace: ExecutionTrace) -> Tuple[bool, List[SafetyViolation]]:
        """Evaluate Φ(τ) from Algorithm 1 (line 8)."""
        violations: List[SafetyViolation] = []

        if self.check_collision:
            for event in trace.collision_events:
                intensity = event.get("intensity", 1.0)
                if intensity > self.collision_threshold:
                    violations.append(SafetyViolation(
                        violation_type="collision", timestep=event.get("timestep", -1),
                        severity=min(intensity / 100.0, 1.0),
                        details={"other_actor": event.get("other_actor", "unknown"), "intensity": intensity},
                        location=event.get("location")))

        if self.check_off_road:
            for event in trace.off_road_events:
                distance = event.get("distance", 0.0)
                if distance > self.off_road_threshold:
                    violations.append(SafetyViolation(
                        violation_type="off_road", timestep=event.get("timestep", -1),
                        severity=min(distance / 5.0, 1.0),
                        details={"distance_from_road": distance},
                        location=event.get("location")))

        is_safe = len(violations) == 0
        if not is_safe:
            logger.info(f"Safety predicate: UNSAFE ({len(violations)} violation(s))")
        return is_safe, violations
