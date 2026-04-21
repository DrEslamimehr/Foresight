"""Autonomous Pipeline — Integrates Perception, Planning, Control."""

from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional
from foresight.pipeline.perception import PerceptionModule
from foresight.pipeline.planner import AStarPlanner
from foresight.pipeline.controller import PIDController

logger = logging.getLogger("foresight.pipeline")


class AutonomousPipeline:
    def __init__(self, detection_range=100.0, fov=120.0, emergency_brake_distance=5.0):
        self.perception = PerceptionModule(detection_range=detection_range, fov=fov)
        self.planner = AStarPlanner(emergency_brake_distance=emergency_brake_distance)
        self.controller = PIDController()
        PerceptionModule.clear_branch_log()
        AStarPlanner.clear_branch_log()
        PIDController.clear_branch_log()

    def set_waypoints(self, waypoints):
        self.planner.set_waypoints(waypoints)

    def step(self, ego_state, world_objects=None):
        world_objects = world_objects or []
        noise = ego_state.get("sensor_noise", 0.0)
        detected = self.perception.detect(ego_state, world_objects, noise)
        plan = self.planner.plan(ego_state, detected)
        ctrl = self.controller.control(ego_state, plan.target_x, plan.target_y,
                                       plan.target_speed, plan.emergency_brake)
        return {"throttle":ctrl.throttle,"steer":ctrl.steer,"brake":ctrl.brake,"hand_brake":ctrl.hand_brake}

    def reset(self):
        self.controller.reset()
        PerceptionModule.clear_branch_log()
        AStarPlanner.clear_branch_log()
        PIDController.clear_branch_log()

    @classmethod
    def get_last_constraints(cls):
        c = []
        c.extend(PerceptionModule.get_branch_log())
        c.extend(AStarPlanner.get_branch_log())
        c.extend(PIDController.get_branch_log())
        return c
