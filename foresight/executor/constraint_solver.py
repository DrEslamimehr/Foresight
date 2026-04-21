"""
Constraint Solver — Z3 SMT solver for SMTSOLVE and GENERATEINPUT (Algorithm 1).
"""

from __future__ import annotations
import copy
import logging
import re
from typing import Any, Dict, Optional

import z3

from foresight.core.path_constraint import PathConstraint, Constraint

logger = logging.getLogger("foresight.executor.solver")

Z3_TYPE_MAP = {
    "int": z3.IntSort(), "int32": z3.BitVecSort(32), "int64": z3.BitVecSort(64),
    "uint32": z3.BitVecSort(32), "uint64": z3.BitVecSort(64),
    "float": z3.RealSort(), "float32": z3.RealSort(), "float64": z3.RealSort(),
    "double": z3.RealSort(), "bool": z3.BoolSort(),
}


class ConstraintSolver:
    """Z3-based SMT solver for path constraints."""

    def __init__(self, timeout=60000, backend="z3"):
        self.timeout = timeout
        self._z3_vars: Dict[str, z3.ExprRef] = {}

    def solve(self, path_constraint: PathConstraint) -> Optional[Dict[str, Any]]:
        """SMTSOLVE(pc') — line 12 of Algorithm 1."""
        solver = z3.Solver()
        solver.set("timeout", self.timeout)
        self._z3_vars.clear()

        for c in path_constraint:
            self._declare_variables(c)
            expr = self._constraint_to_z3(c)
            if expr is not None:
                solver.add(expr)

        result = solver.check()
        if result == z3.sat:
            return self._extract_solution(solver.model())
        elif result == z3.unsat:
            return None
        else:
            raise TimeoutError("Z3 solver timeout")

    def generate_input(self, solution: Dict[str, Any], original: Dict[str, Any]) -> Dict[str, Any]:
        """GENERATEINPUT(σ) — line 14 of Algorithm 1."""
        new_input = copy.deepcopy(original)
        seq = new_input.get("input_sequence", [])

        for var, val in solution.items():
            parts = var.split("_")
            if len(parts) >= 3:
                field = "_".join(parts[1:-1])
                try:
                    ts = int(parts[-1])
                    if ts < len(seq): seq[ts][field] = val; continue
                except ValueError:
                    field = "_".join(parts[1:])
                if field in new_input: new_input[field] = val

            elif var in ("sensor_noise", "wind", "friction"):
                for s in seq: s[var] = val

            elif var.startswith("actor_"):
                ap = var.split("_", 2)
                if len(ap) >= 3:
                    try:
                        idx = int(ap[1])
                        actors = new_input.get("actors", [])
                        if idx < len(actors): actors[idx][ap[2]] = val
                    except (ValueError, IndexError): pass

        return new_input

    def _declare_variables(self, constraint):
        for name, vtype in constraint.variables.items():
            if name not in self._z3_vars:
                sort = Z3_TYPE_MAP.get(vtype.lower(), z3.IntSort())
                if isinstance(sort, z3.BoolSortRef):
                    self._z3_vars[name] = z3.Bool(name)
                elif isinstance(sort, z3.BitVecSortRef):
                    self._z3_vars[name] = z3.BitVec(name, sort.size())
                elif isinstance(sort, z3.ArithSortRef) and sort.is_real():
                    self._z3_vars[name] = z3.Real(name)
                else:
                    self._z3_vars[name] = z3.Int(name)

    def _constraint_to_z3(self, constraint):
        condition = constraint.condition.strip()
        try:
            expr = self._parse_condition(condition)
            if expr is not None:
                return expr if constraint.taken else z3.Not(expr)
        except Exception as e:
            logger.debug(f"Parse failed '{condition}': {e}")
        return None

    def _parse_condition(self, cond):
        cond = cond.strip()
        if cond.startswith("("): return self._parse_smt_expr(cond)
        for op_s, op_f in [(">=",lambda a,b:a>=b),("<=",lambda a,b:a<=b),
                           ("!=",lambda a,b:a!=b),("==",lambda a,b:a==b),
                           (">",lambda a,b:a>b),("<",lambda a,b:a<b)]:
            if op_s in cond:
                parts = cond.split(op_s, 1)
                if len(parts)==2:
                    l,r = self._parse_value(parts[0].strip()), self._parse_value(parts[1].strip())
                    if l is not None and r is not None: return op_f(l, r)
        if cond.startswith("!"):
            v = cond[1:].strip()
            if v in self._z3_vars: return z3.Not(self._z3_vars[v])
        if cond in self._z3_vars: return self._z3_vars[cond]
        return None

    def _parse_value(self, s):
        s = s.strip()
        if s in self._z3_vars: return self._z3_vars[s]
        try:
            return z3.RealVal(s) if "." in s else z3.IntVal(int(s))
        except ValueError: pass
        if s.lower()=="true": return z3.BoolVal(True)
        if s.lower()=="false": return z3.BoolVal(False)
        for op, fn in [("+",lambda a,b:a+b),("-",lambda a,b:a-b),("*",lambda a,b:a*b)]:
            if op in s:
                p = s.split(op,1)
                if len(p)==2:
                    a,b = self._parse_value(p[0].strip()), self._parse_value(p[1].strip())
                    if a is not None and b is not None: return fn(a,b)
        if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', s):
            self._z3_vars[s] = z3.Int(s)
            return self._z3_vars[s]
        return None

    def _parse_smt_expr(self, expr):
        try:
            decls = ""
            for n, v in self._z3_vars.items():
                s = v.sort()
                if isinstance(s, z3.BoolSortRef): decls += f"(declare-const {n} Bool)\n"
                elif isinstance(s, z3.BitVecSortRef): decls += f"(declare-const {n} (_ BitVec {s.size()}))\n"
                elif isinstance(s, z3.ArithSortRef):
                    decls += f"(declare-const {n} {'Real' if s.is_real() else 'Int'})\n"
            parsed = z3.parse_smt2_string(f"{decls}(assert {expr})\n(check-sat)")
            if len(parsed) > 0: return parsed[0]
        except: pass
        return None

    def _extract_solution(self, model):
        sol = {}
        for name, var in self._z3_vars.items():
            val = model.eval(var, model_completion=True)
            if z3.is_int_value(val): sol[name] = val.as_long()
            elif z3.is_rational_value(val): sol[name] = float(val.as_fraction())
            elif z3.is_bv_value(val): sol[name] = val.as_long()
            elif z3.is_true(val): sol[name] = True
            elif z3.is_false(val): sol[name] = False
            else: sol[name] = str(val)
        return sol
