"""
Directed Execution Engine — Core Algorithm 1 Implementation.

Algorithm 1: Directed Execution Algorithm
Require: Program P, safety predicate Φ, seed input I0
1: Q ← {I0}; V ← ∅
2: while Q ≠ ∅ do
3:     I ← SELECTNEXT(Q)
4:     (τ, pc) ← EXECUTECONCRETE(P, I)
5:     if pc ∈ V then continue
6:     V ← V ∪ {pc}
7:     if ¬Φ(τ) then return (I, τ)
8:     for j = 1 to |pc| do
9:         pc' ← c1 ∧ ... ∧ c_{j-1} ∧ ¬c_j
10:        σ ← SMTSOLVE(pc')
11:        if σ ≠ UNSAT then
12:            I' ← GENERATEINPUT(σ)
13:            Q ← Q ∪ {I'}
14: return ∅
"""

from __future__ import annotations
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

from foresight.core.path_constraint import PathConstraint
from foresight.core.priority_queue import PriorityInputQueue
from foresight.core.safety_predicate import SafetyPredicate, SafetyViolation, ExecutionTrace
from foresight.executor.concrete_executor import ConcreteExecutor
from foresight.executor.symbolic_executor import SymbolicExecutor
from foresight.executor.constraint_solver import ConstraintSolver
from foresight.reporting.reporter import FailureReporter

logger = logging.getLogger("foresight.core.engine")


class DirectedExecutionEngine:
    """Main engine implementing Algorithm 1."""

    def __init__(self, concrete_executor, symbolic_executor, constraint_solver,
                 safety_predicate, reporter, alpha=0.3, beta=0.3, gamma=0.4,
                 timeout=7200, max_iterations=10000):
        self.concrete_executor = concrete_executor
        self.symbolic_executor = symbolic_executor
        self.solver = constraint_solver
        self.safety_predicate = safety_predicate
        self.reporter = reporter
        self.timeout = timeout
        self.max_iterations = max_iterations

        # Line 1: Q ← {I0}; V ← ∅
        self.queue = PriorityInputQueue(alpha=alpha, beta=beta, gamma=gamma)
        self.visited: Set[str] = set()

        self.stats = {
            "iterations": 0, "failures_found": 0, "paths_explored": 0,
            "paths_skipped": 0, "solver_calls": 0, "solver_sat": 0,
            "solver_unsat": 0, "solver_timeout": 0, "total_time": 0.0,
            "unique_branches_covered": 0,
        }
        self._all_covered_branches: Set[str] = set()

    def run(self, seed_inputs: List[Any]) -> List[Dict[str, Any]]:
        """Execute Algorithm 1."""
        start_time = time.time()
        failures = []

        # Line 1: Q ← {I0}
        for seed in seed_inputs:
            self.queue.push(seed, metadata={"depth": 0, "target_branches": set(),
                                            "negated_branch": "", "source": "seed"})
        logger.info(f"Initialized queue with {len(seed_inputs)} seed input(s)")

        # Line 2: while Q ≠ ∅
        iteration = 0
        while not self.queue.is_empty():
            elapsed = time.time() - start_time
            if elapsed >= self.timeout:
                logger.info(f"Timeout reached ({self.timeout}s). Stopping.")
                break
            if iteration >= self.max_iterations:
                logger.info(f"Max iterations ({self.max_iterations}) reached.")
                break

            iteration += 1
            self.stats["iterations"] = iteration

            # Line 3: I ← SELECTNEXT(Q)
            input_data = self.queue.pop()
            logger.info(f"[Iteration {iteration}] queue={len(self.queue)} visited={len(self.visited)}")

            try:
                # Line 4: (τ, pc) ← EXECUTECONCRETE(P, I)
                trace, path_constraint = self.concrete_executor.execute(input_data)

                if path_constraint is None:
                    continue

                # Line 5: if pc ∈ V then continue
                sig = path_constraint.signature()
                if sig in self.visited:
                    self.stats["paths_skipped"] += 1
                    continue

                # Line 6: V ← V ∪ {pc}
                self.visited.add(sig)
                self.stats["paths_explored"] += 1
                covered = path_constraint.branch_ids()
                self._all_covered_branches.update(covered)
                self.queue.update_coverage(covered)
                self.stats["unique_branches_covered"] = len(self._all_covered_branches)

                # Line 7-9: if ¬Φ(τ) then return (I, τ)
                is_safe, violations = self.safety_predicate.evaluate(trace)
                if not is_safe:
                    self.stats["failures_found"] += 1
                    report = self.reporter.report_failure(
                        input_data=input_data, trace=trace,
                        path_constraint=path_constraint, violations=violations,
                        iteration=iteration, elapsed_time=elapsed)
                    failures.append(report)
                    logger.warning(f"FAILURE FOUND at iteration {iteration}! ({len(violations)} violation(s))")

                # Lines 10-17: Negate each constraint and solve
                self._generate_new_inputs(path_constraint, input_data)

            except Exception as e:
                logger.error(f"Error in iteration {iteration}: {e}", exc_info=True)

        self.stats["total_time"] = time.time() - start_time
        self._log_final_stats()
        return failures

    def _generate_new_inputs(self, path_constraint, original_input):
        """Lines 10-17: for j=1 to |pc|, negate, solve, generate."""
        for j in range(len(path_constraint)):
            negated_pc = path_constraint.negate_at(j)
            if negated_pc.signature() in self.visited:
                continue

            self.stats["solver_calls"] += 1
            try:
                solution = self.solver.solve(negated_pc)
            except TimeoutError:
                self.stats["solver_timeout"] += 1
                continue

            if solution is not None:
                self.stats["solver_sat"] += 1
                new_input = self.solver.generate_input(solution, original_input)
                metadata = {"depth": j + 1, "target_branches": negated_pc.branch_ids(),
                            "negated_branch": path_constraint[j].branch_id,
                            "source": f"negate_{j}"}
                self.queue.push(new_input, metadata=metadata)
            else:
                self.stats["solver_unsat"] += 1

    def _log_final_stats(self):
        s = self.stats
        logger.info("=" * 60)
        logger.info("FORESIGHT EXECUTION COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Total time:          {s['total_time']:.1f}s")
        logger.info(f"Iterations:          {s['iterations']}")
        logger.info(f"Paths explored:      {s['paths_explored']}")
        logger.info(f"Paths skipped (dup): {s['paths_skipped']}")
        logger.info(f"Failures found:      {s['failures_found']}")
        logger.info(f"Branches covered:    {s['unique_branches_covered']}")
        logger.info(f"Solver calls:        {s['solver_calls']}")
        logger.info(f"  SAT: {s['solver_sat']}  UNSAT: {s['solver_unsat']}  Timeout: {s['solver_timeout']}")
        logger.info("=" * 60)

    def get_stats(self) -> Dict[str, Any]:
        return dict(self.stats)
