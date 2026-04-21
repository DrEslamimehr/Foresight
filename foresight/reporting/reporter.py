"""Failure Reporter — JSON reports for discovered failures."""

from __future__ import annotations
import json
import logging
import os
import time
from typing import Any, Dict, List
from foresight.core.path_constraint import PathConstraint
from foresight.core.safety_predicate import ExecutionTrace, SafetyViolation

logger = logging.getLogger("foresight.reporting")


class FailureReporter:
    def __init__(self, output_dir="output/failures"):
        self.output_dir = output_dir
        self._count = 0
        os.makedirs(output_dir, exist_ok=True)

    def report_failure(self, input_data, trace, path_constraint, violations,
                       iteration, elapsed_time):
        self._count += 1
        fid = f"failure_{self._count:04d}"
        report = {
            "failure_id": fid,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "iteration": iteration,
            "elapsed_time_seconds": round(elapsed_time, 2),
            "input_data": input_data,
            "trace_summary": trace.to_dict(),
            "path_constraint": path_constraint.to_dict(),
            "violations": [v.to_dict() for v in violations],
            "violation_count": len(violations),
            "violation_types": list({v.violation_type for v in violations}),
            "max_severity": max((v.severity for v in violations), default=0.0),
        }
        fp = os.path.join(self.output_dir, f"{fid}.json")
        with open(fp, "w") as f: json.dump(report, f, indent=2, default=str)
        logger.info(f"Failure report saved: {fp}")
        return report

    def generate_summary(self, all_failures):
        if not all_failures: return {"total_failures": 0}
        tc = {}
        for f in all_failures:
            for t in f.get("violation_types",[]): tc[t] = tc.get(t,0)+1
        summary = {
            "total_failures": len(all_failures),
            "violation_type_counts": tc,
            "avg_time_to_failure": sum(f.get("elapsed_time_seconds",0) for f in all_failures)/len(all_failures),
            "first_failure_time": all_failures[0].get("elapsed_time_seconds",0),
            "max_severity": max(f.get("max_severity",0) for f in all_failures),
            "failures": [{"failure_id":f["failure_id"],"iteration":f["iteration"],
                          "elapsed_time":f["elapsed_time_seconds"],"violations":f["violation_count"],
                          "types":f["violation_types"]} for f in all_failures],
        }
        fp = os.path.join(self.output_dir, "summary.json")
        with open(fp, "w") as f: json.dump(summary, f, indent=2)
        return summary
