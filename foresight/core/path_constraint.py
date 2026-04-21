"""
Path constraint representation for directed execution.

A path constraint is a conjunction of branch conditions encountered
during a concrete execution.
"""

from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field
from typing import List, Optional, Any, Dict


@dataclass
class Constraint:
    """A single branch constraint from program execution."""
    branch_id: str
    condition: str
    taken: bool
    variables: Dict[str, str] = field(default_factory=dict)
    source_location: Optional[str] = None

    def negate(self) -> Constraint:
        """Return a new constraint with the branch direction negated."""
        return Constraint(
            branch_id=self.branch_id, condition=self.condition,
            taken=not self.taken, variables=dict(self.variables),
            source_location=self.source_location,
        )

    def to_smt(self) -> str:
        return self.condition if self.taken else f"(not {self.condition})"

    def to_dict(self) -> Dict[str, Any]:
        return {"branch_id": self.branch_id, "condition": self.condition,
                "taken": self.taken, "variables": self.variables,
                "source_location": self.source_location}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> Constraint:
        return cls(**d)


@dataclass
class PathConstraint:
    """A sequence of constraints representing a full execution path.
    Corresponds to 'pc' in Algorithm 1."""
    constraints: List[Constraint] = field(default_factory=list)

    def __len__(self): return len(self.constraints)
    def __iter__(self): return iter(self.constraints)
    def __getitem__(self, idx): return self.constraints[idx]

    def add(self, constraint: Constraint):
        self.constraints.append(constraint)

    def signature(self) -> str:
        """Unique hash for visited-set check (line 5 of Algorithm 1)."""
        path_repr = "|".join(f"{c.branch_id}:{'T' if c.taken else 'F'}" for c in self.constraints)
        return hashlib.sha256(path_repr.encode()).hexdigest()

    def prefix(self, length: int) -> PathConstraint:
        return PathConstraint(constraints=list(self.constraints[:length]))

    def negate_at(self, index: int) -> PathConstraint:
        """Line 12: pc' = c1 ∧ ... ∧ c_{j-1} ∧ ¬c_j"""
        new_constraints = []
        for i in range(index):
            c = self.constraints[i]
            new_constraints.append(Constraint(
                branch_id=c.branch_id, condition=c.condition,
                taken=c.taken, variables=dict(c.variables),
                source_location=c.source_location))
        new_constraints.append(self.constraints[index].negate())
        return PathConstraint(constraints=new_constraints)

    def depth(self) -> int: return len(self.constraints)
    def branch_ids(self) -> set: return {c.branch_id for c in self.constraints}

    def to_dict(self) -> Dict[str, Any]:
        return {"constraints": [c.to_dict() for c in self.constraints], "signature": self.signature()}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> PathConstraint:
        return cls(constraints=[Constraint.from_dict(c) for c in d["constraints"]])

    def to_json(self) -> str: return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_json(cls, s: str) -> PathConstraint: return cls.from_dict(json.loads(s))
