"""Control Module — PID controller for lateral/longitudinal control."""

from __future__ import annotations
import math
import logging
from dataclasses import dataclass
from typing import Dict, Any, List

logger = logging.getLogger("foresight.pipeline.controller")

@dataclass
class ControlOutput:
    throttle: float; steer: float; brake: float; hand_brake: bool = False


class PIDController:
    _branch_log: List[Dict[str, Any]] = []

    def __init__(self, lat_kp=1.0, lat_ki=0.01, lat_kd=0.1,
                 lon_kp=0.5, lon_ki=0.01, lon_kd=0.05,
                 max_steer=0.7, max_throttle=0.8, max_brake=1.0):
        self.lat_kp, self.lat_ki, self.lat_kd = lat_kp, lat_ki, lat_kd
        self.lon_kp, self.lon_ki, self.lon_kd = lon_kp, lon_ki, lon_kd
        self.max_steer, self.max_throttle, self.max_brake = max_steer, max_throttle, max_brake
        self._lat_i = self._lat_p = self._lon_i = self._lon_p = 0.0
        self._dt = 0.05

    def control(self, ego_state, target_x, target_y, target_speed, emergency_brake=False):
        self._log("ctrl_emergency", "emergency_brake", emergency_brake, {"emergency_brake":"bool"})
        if emergency_brake:
            return ControlOutput(0.0, 0.0, self.max_brake)

        ex, ey = ego_state.get("x",0), ego_state.get("y",0)
        eyaw, espd = math.radians(ego_state.get("yaw",0)), ego_state.get("speed",0)

        # Lateral PID
        ae = math.atan2(target_y-ey, target_x-ex) - eyaw
        while ae > math.pi: ae -= 2*math.pi
        while ae < -math.pi: ae += 2*math.pi
        self._lat_i += ae * self._dt
        ld = (ae - self._lat_p) / self._dt; self._lat_p = ae
        steer = max(-self.max_steer, min(self.max_steer,
                    self.lat_kp*ae + self.lat_ki*self._lat_i + self.lat_kd*ld))

        ls = abs(steer) > 0.3
        self._log("ctrl_large_steer", "abs(steer) > 0.3", ls, {"steer":"float"})

        # Longitudinal PID
        se = target_speed - espd
        self._lon_i += se * self._dt
        sd = (se - self._lon_p) / self._dt; self._lon_p = se
        lc = self.lon_kp*se + self.lon_ki*self._lon_i + self.lon_kd*sd

        acc = lc > 0
        self._log("ctrl_accel_brake", "lon_control > 0", acc, {"lon_control":"float"})
        throttle = min(self.max_throttle, lc) if acc else 0.0
        brake = 0.0 if acc else min(self.max_brake, abs(lc))

        hs = espd > 50.0
        self._log("ctrl_high_speed", "speed > 50.0", hs, {"speed":"float"})
        if hs and ls: throttle *= 0.5

        return ControlOutput(throttle, steer, brake)

    def reset(self):
        self._lat_i = self._lat_p = self._lon_i = self._lon_p = 0.0

    @classmethod
    def _log(cls, bid, cond, taken, variables):
        cls._branch_log.append({"branch_id":bid,"condition":cond,"taken":taken,"variables":variables,"source":"controller.py"})
    @classmethod
    def get_branch_log(cls): return list(cls._branch_log)
    @classmethod
    def clear_branch_log(cls): cls._branch_log.clear()
