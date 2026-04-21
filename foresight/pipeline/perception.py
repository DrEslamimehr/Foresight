"""Perception Module — Simplified object detection with instrumentation."""

from __future__ import annotations
import math
import random
import logging
from dataclasses import dataclass
from typing import Dict, Any, List

logger = logging.getLogger("foresight.pipeline.perception")


@dataclass
class DetectedObject:
    obj_id: int; obj_type: str; x: float; y: float
    distance: float; bearing: float; speed: float = 0.0; confidence: float = 1.0


class PerceptionModule:
    _branch_log: List[Dict[str, Any]] = []

    def __init__(self, detection_range=100.0, fov=120.0, noise_std=0.0):
        self.detection_range = detection_range
        self.fov = fov
        self.noise_std = noise_std
        self._counter = 0

    def detect(self, ego_state, world_objects, sensor_noise=0.0):
        detected = []
        ex, ey = ego_state.get("x",0.0), ego_state.get("y",0.0)
        eyaw = math.radians(ego_state.get("yaw",0.0))
        eff_noise = self.noise_std + sensor_noise

        for obj in world_objects:
            ox, oy = obj.get("x",0.0), obj.get("y",0.0)
            dx, dy = ox - ex, oy - ey
            dist = math.sqrt(dx*dx + dy*dy)

            self._log("perc_distance_check", f"distance <= {self.detection_range}",
                      dist <= self.detection_range, {"distance":"float"})
            if dist > self.detection_range: continue

            bearing = math.degrees(math.atan2(dy, dx) - eyaw) % 360
            if bearing > 180: bearing -= 360
            half_fov = self.fov / 2
            in_fov = abs(bearing) <= half_fov
            self._log("perc_fov_check", f"abs(bearing) <= {half_fov}", in_fov, {"bearing":"float"})
            if not in_fov: continue

            nx = random.gauss(0, eff_noise) if eff_noise > 0 else 0
            ny = random.gauss(0, eff_noise) if eff_noise > 0 else 0
            conf = max(0.0, 1.0 - dist/self.detection_range - min(eff_noise*0.1, 0.5))
            self._log("perc_confidence", "confidence > 0.3", conf > 0.3, {"confidence":"float"})

            self._counter += 1
            detected.append(DetectedObject(self._counter, obj.get("type","unknown"),
                                           ox+nx, oy+ny, dist, bearing, obj.get("speed",0.0), conf))
        return detected

    @classmethod
    def _log(cls, bid, cond, taken, variables):
        cls._branch_log.append({"branch_id":bid,"condition":cond,"taken":taken,
                                "variables":variables,"source":"perception.py"})
    @classmethod
    def get_branch_log(cls): return list(cls._branch_log)
    @classmethod
    def clear_branch_log(cls): cls._branch_log.clear()
