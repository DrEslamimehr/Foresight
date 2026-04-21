"""Scenario Loader — Loads SafeBench and seed scenarios."""

from __future__ import annotations
import json
import logging
import os
from typing import Any, Dict, List

logger = logging.getLogger("foresight.carla.scenario_loader")

SAFEBENCH_SCENARIOS = {
    "straight_obstacle": {"description":"Obstacle on straight road",
        "actors":[{"type":"static.prop.container","spawn_point":{"x":80,"y":0,"z":0.5}}]},
    "left_turn": {"description":"Left turn at intersection",
        "waypoints":[{"x":0,"y":0,"z":0},{"x":30,"y":0,"z":0},{"x":50,"y":-20,"z":0},{"x":50,"y":-50,"z":0}]},
    "right_turn": {"description":"Right turn at intersection",
        "waypoints":[{"x":0,"y":0,"z":0},{"x":30,"y":0,"z":0},{"x":50,"y":20,"z":0},{"x":50,"y":50,"z":0}]},
    "pedestrian_crossing": {"description":"Pedestrian crossing",
        "actors":[{"type":"walker.pedestrian.0001","spawn_point":{"x":60,"y":-5,"z":0.5,"yaw":90},"speed":1.4}]},
    "jaywalking_pedestrian": {"description":"Jaywalking from behind parked car",
        "actors":[{"type":"vehicle.audi.a2","spawn_point":{"x":55,"y":3.5,"z":0.5},"autopilot":False},
                  {"type":"walker.pedestrian.0002","spawn_point":{"x":57,"y":5,"z":0.5,"yaw":-90},"speed":2.0,"trigger_distance":20.0}]},
    "sudden_obstacle": {"description":"Sudden obstacle on road",
        "actors":[{"type":"static.prop.trafficcone01","spawn_point":{"x":70,"y":0,"z":0.5},"trigger_distance":30.0}]},
    "lane_change_cutin": {"description":"Vehicle cuts in from adjacent lane",
        "actors":[{"type":"vehicle.tesla.model3","spawn_point":{"x":40,"y":3.5,"z":0.5},"behavior":"cut_in","trigger_distance":25.0}]},
    "following_lead_vehicle": {"description":"Lead vehicle suddenly brakes",
        "actors":[{"type":"vehicle.audi.tt","spawn_point":{"x":30,"y":0,"z":0.5},"behavior":"sudden_brake","initial_speed":30.0}]},
    "highway_merge": {"description":"Highway merge with traffic",
        "actors":[{"type":"vehicle.bmw.grandtourer","spawn_point":{"x":60,"y":-3.5,"z":0.5},"autopilot":True},
                  {"type":"vehicle.chevrolet.impala","spawn_point":{"x":80,"y":-3.5,"z":0.5},"autopilot":True}]},
    "construction_zone": {"description":"Construction zone navigation",
        "actors":[{"type":"static.prop.trafficcone01","spawn_point":{"x":50,"y":0,"z":0.5}},
                  {"type":"static.prop.trafficcone01","spawn_point":{"x":55,"y":0,"z":0.5}},
                  {"type":"static.prop.trafficcone01","spawn_point":{"x":60,"y":0,"z":0.5}}]},
}


class ScenarioLoader:
    def __init__(self, seed_dir="config/seeds"):
        self.seed_dir = seed_dir

    def load_seed(self, name):
        fp = os.path.join(self.seed_dir, f"{name}.json")
        if os.path.exists(fp):
            with open(fp) as f: return json.load(f)
        return self.generate_default_seed(name)

    def load_safebench_scenario(self, name):
        key = name.lower().replace(" ","_")
        base = SAFEBENCH_SCENARIOS.get(key, {})
        return {
            "scenario": key, "description": base.get("description",""),
            "duration": 15.0,
            "ego_vehicle": {"type":"vehicle.tesla.model3","spawn_point":{"x":0,"y":0,"z":0.5,"yaw":0},"target_speed":30.0},
            "environment": {"weather":"ClearNoon"},
            "actors": base.get("actors",[]),
            "waypoints": base.get("waypoints",[{"x":50,"y":0,"z":0},{"x":100,"y":0,"z":0},{"x":150,"y":0,"z":0}]),
            "input_sequence": [{"timestep":i,"sensor_noise":0.0,"wind":0.0,"friction":1.0} for i in range(10)],
        }

    def generate_default_seed(self, name="default"):
        return {
            "scenario": name, "duration": 10.0,
            "ego_vehicle": {"type":"vehicle.tesla.model3","spawn_point":{"x":0,"y":0,"z":0.5,"yaw":0},"target_speed":30.0},
            "environment": {"weather":"ClearNoon"}, "actors": [],
            "waypoints": [{"x":50,"y":0,"z":0},{"x":100,"y":0,"z":0}],
            "input_sequence": [{"timestep":i,"sensor_noise":0.0,"wind":0.0,"friction":1.0} for i in range(5)],
        }

    def list_scenarios(self):
        s = list(SAFEBENCH_SCENARIOS.keys())
        if os.path.isdir(self.seed_dir):
            for f in os.listdir(self.seed_dir):
                if f.endswith(".json"):
                    n = f[:-5]
                    if n not in s: s.append(n)
        return sorted(s)
