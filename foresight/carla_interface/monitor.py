"""Safety Monitor — Real-time collision and off-road detection."""

from __future__ import annotations
import logging
import math
from typing import Any, Dict, List, Optional

logger = logging.getLogger("foresight.carla.monitor")

try:
    import carla; CARLA_AVAILABLE = True
except ImportError:
    CARLA_AVAILABLE = False


class SafetyMonitor:
    def __init__(self):
        self._collision_events = []
        self._off_road_events = []
        self._all_events = []
        self._state_history = []
        self._collision_sensor = self._lane_sensor = None
        self._timestep = 0

    def attach_to_vehicle(self, world, ego):
        if not CARLA_AVAILABLE: return
        bp = world.get_blueprint_library()
        self._collision_sensor = world.spawn_actor(bp.find("sensor.other.collision"),
                                                   carla.Transform(), attach_to=ego)
        self._collision_sensor.listen(self._on_collision)
        self._lane_sensor = world.spawn_actor(bp.find("sensor.other.lane_invasion"),
                                              carla.Transform(), attach_to=ego)
        self._lane_sensor.listen(self._on_lane_invasion)

    def detach(self):
        for s in [self._collision_sensor, self._lane_sensor]:
            if s:
                try: s.stop(); s.destroy()
                except: pass
        self._collision_sensor = self._lane_sensor = None

    def reset(self):
        self._collision_events.clear(); self._off_road_events.clear()
        self._all_events.clear(); self._state_history.clear(); self._timestep = 0

    def tick(self, state=None):
        self._timestep += 1
        if state: self._state_history.append(state)

    def get_collision_events(self): return list(self._collision_events)
    def get_off_road_events(self): return list(self._off_road_events)
    def get_all_events(self): return list(self._all_events)
    def get_state_history(self): return list(self._state_history)

    def _on_collision(self, event):
        imp = event.normal_impulse
        intensity = math.sqrt(imp.x**2 + imp.y**2 + imp.z**2)
        d = {"timestep":self._timestep,"other_actor":event.other_actor.type_id if event.other_actor else "unknown",
             "intensity":intensity,"normal_impulse":{"x":imp.x,"y":imp.y,"z":imp.z},
             "location":{"x":event.transform.location.x,"y":event.transform.location.y,"z":event.transform.location.z}}
        self._collision_events.append(d)
        self._all_events.append({"type":"collision",**d})

    def _on_lane_invasion(self, event):
        for m in event.crossed_lane_markings:
            d = {"timestep":self._timestep,"lane_type":str(m.type),"distance":1.0,
                 "location":{"x":event.transform.location.x,"y":event.transform.location.y,"z":event.transform.location.z}}
            if "Solid" in str(m.type) or "NONE" in str(m.type):
                self._off_road_events.append(d)
                self._all_events.append({"type":"off_road",**d})
