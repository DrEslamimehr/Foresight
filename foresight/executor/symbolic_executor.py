"""
Symbolic Executor — KLEE wrapper for path-guided symbolic execution.
Falls back to lightweight constraint extraction if KLEE is not available.
"""

from __future__ import annotations
import logging
import os
import subprocess
import tempfile
from typing import Any, Dict, List, Optional

from foresight.core.path_constraint import PathConstraint, Constraint

logger = logging.getLogger("foresight.executor.symbolic")


class SymbolicExecutor:
    """Wrapper around KLEE symbolic execution engine."""

    def __init__(self, klee_binary="klee", timeout=120, max_memory=8192,
                 output_dir="output/klee", bitcode_path=None):
        self.klee_binary = klee_binary
        self.timeout = timeout
        self.max_memory = max_memory
        self.output_dir = output_dir
        self.bitcode_path = bitcode_path
        self._klee_available = self._check_klee()
        os.makedirs(output_dir, exist_ok=True)

    def _check_klee(self) -> bool:
        try:
            r = subprocess.run([self.klee_binary, "--version"],
                               capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                logger.info(f"KLEE found: {r.stdout.strip().split(chr(10))[0]}")
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        logger.warning("KLEE not found. Using lightweight constraint extraction.")
        return False

    def execute_path(self, trace_file, path_constraint=None) -> PathConstraint:
        if self._klee_available and self.bitcode_path:
            return self._execute_with_klee(trace_file)
        return self._extract_lightweight(trace_file, path_constraint)

    def _execute_with_klee(self, trace_file):
        klee_out = tempfile.mkdtemp(dir=self.output_dir, prefix="klee_")
        cmd = [self.klee_binary, f"--max-time={self.timeout}",
               f"--max-memory={self.max_memory}", f"--output-dir={klee_out}",
               "--guided-path", trace_file, "--output-constraints",
               "--write-smt2s", self.bitcode_path]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout+30)
            return self._parse_klee_output(klee_out)
        except subprocess.TimeoutExpired:
            logger.error("KLEE timed out")
            return PathConstraint()

    def _parse_klee_output(self, output_dir):
        pc = PathConstraint()
        for f in sorted(os.listdir(output_dir)):
            if f.endswith(".smt2"):
                with open(os.path.join(output_dir, f)) as fh:
                    for line in fh:
                        if line.strip().startswith("(assert"):
                            body = line.strip()[len("(assert "):-1].strip()
                            pc.add(Constraint(branch_id=f"klee_{f}", condition=body,
                                              taken=True, source_location=f))
        return pc

    def _extract_lightweight(self, trace_file, path_constraint=None):
        if path_constraint and len(path_constraint) > 0:
            return path_constraint
        if not os.path.exists(trace_file):
            return PathConstraint()
        pc = PathConstraint()
        with open(trace_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"): continue
                parts = line.split("|")
                if len(parts) >= 3:
                    variables = {}
                    if len(parts) > 3 and parts[3]:
                        for vd in parts[3].split(","):
                            if ":" in vd:
                                vn, vt = vd.split(":", 1)
                                variables[vn.strip()] = vt.strip()
                    pc.add(Constraint(branch_id=parts[0], condition=parts[1],
                                     taken=parts[2].lower()=="true", variables=variables,
                                     source_location=parts[4] if len(parts)>4 else None))
        return pc
