"""
Concrete Executor — EXECUTECONCRETE(P, I) from Algorithm 1 (line 4).
Runs the pipeline in CARLA and returns (τ, pc).
"""

from __future__ import annotations
import json
import logging
import os
import subprocess
import time
from typing import Any, Dict, Optional, Tuple

from foresight.core.path_constraint import PathConstraint, Constraint
from foresight.core.safety_predicate import ExecutionTrace
from foresight.carla_interface.simulator import CarlaSimulator
from foresight.carla_interface.monitor import SafetyMonitor

logger = logging.getLogger("foresight.executor.concrete")


class ConcreteExecutor:
    """Runs the autonomous pipeline concretely in CARLA."""

    def __init__(self, simulator, monitor, pipeline_binary="sample_pipeline/build/av_pipeline",
                 trace_file="output/traces/path.trace", trace_dir="output/traces"):
        self.simulator = simulator
        self.monitor = monitor
        self.pipeline_binary = pipeline_binary
        self.trace_file = trace_file
        self.trace_dir = trace_dir
        self._execution_count = 0
        os.makedirs(trace_dir, exist_ok=True)

    def execute(self, input_data: Dict[str, Any]) -> Tuple[ExecutionTrace, Optional[PathConstraint]]:
        """Execute the pipeline concretely. Returns (trace, path_constraint)."""
        self._execution_count += 1
        eid = self._execution_count
        logger.info(f"Concrete execution #{eid}")
        trace = ExecutionTrace()

        try:
            self.simulator.load_scenario(input_data)
            self.monitor.reset()

            if os.path.exists(self.trace_file):
                os.remove(self.trace_file)

            input_file = os.path.join(self.trace_dir, f"input_{eid}.json")
            with open(input_file, "w") as f:
                json.dump(input_data, f)

            start = time.time()

            if os.path.exists(self.pipeline_binary):
                result = subprocess.run(
                    [self.pipeline_binary, "--input", input_file, "--trace", self.trace_file],
                    capture_output=True, text=True, timeout=120)
                if result.returncode != 0:
                    logger.warning(f"Pipeline exit code {result.returncode}")
            else:
                self._run_python_pipeline(input_data, trace)

            trace.duration = time.time() - start
            trace.collision_events = self.monitor.get_collision_events()
            trace.off_road_events = self.monitor.get_off_road_events()
            trace.events = self.monitor.get_all_events()
            trace.states = self.monitor.get_state_history()

            pc = self._parse_trace_file()
            if pc is None:
                pc = self._get_python_constraints()

            logger.info(f"Execution #{eid}: {trace.duration:.2f}s, "
                        f"collisions={len(trace.collision_events)}, constraints={len(pc) if pc else 0}")
            return trace, pc

        except subprocess.TimeoutExpired:
            logger.error(f"Pipeline #{eid} timed out")
            return trace, None
        except Exception as e:
            logger.error(f"Execution #{eid} failed: {e}", exc_info=True)
            return trace, None
        finally:
            self.simulator.cleanup_scenario()

    def _parse_trace_file(self) -> Optional[PathConstraint]:
        """Parse path.trace: branch_id|condition|taken|vars|source"""
        if not os.path.exists(self.trace_file):
            return None
        pc = PathConstraint()
        try:
            with open(self.trace_file) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"): continue
                    parts = line.split("|")
                    if len(parts) < 3: continue
                    variables = {}
                    if len(parts) > 3 and parts[3]:
                        for vd in parts[3].split(","):
                            if ":" in vd:
                                vn, vt = vd.split(":", 1)
                                variables[vn.strip()] = vt.strip()
                    pc.add(Constraint(branch_id=parts[0], condition=parts[1],
                                     taken=parts[2].lower()=="true", variables=variables,
                                     source_location=parts[4] if len(parts)>4 else None))
            return pc if len(pc) > 0 else None
        except Exception as e:
            logger.error(f"Failed to parse trace: {e}")
            return None

    def _run_python_pipeline(self, input_data, trace):
        from foresight.pipeline.pipeline import AutonomousPipeline
        pipeline = AutonomousPipeline()
        pipeline.set_waypoints(input_data.get("waypoints", []))
        for step in input_data.get("input_sequence", []):
            state = self.simulator.get_ego_state() or {"x":0,"y":0,"z":0,"speed":0,"yaw":0}
            state.update(step)
            action = pipeline.step(state)
            self.simulator.apply_control(action)
            self.simulator.tick()
            trace.states.append(state)

    def _get_python_constraints(self):
        from foresight.pipeline.pipeline import AutonomousPipeline
        raw = AutonomousPipeline.get_last_constraints()
        if raw:
            pc = PathConstraint()
            for c in raw:
                pc.add(Constraint(branch_id=c["branch_id"], condition=c["condition"],
                                  taken=c["taken"], variables=c.get("variables",{}),
                                  source_location=c.get("source","python")))
            return pc
        return None
