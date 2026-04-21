"""CARLA Simulator Interface."""

from __future__ import annotations
import logging
import random
from typing import Any, Dict, List, Optional

logger = logging.getLogger("foresight.carla.simulator")

try:
    import carla
    CARLA_AVAILABLE = True
except ImportError:
    CARLA_AVAILABLE = False
    logger.warning("CARLA Python API not found. Install: pip install carla==0.9.14")


class CarlaSimulator:
    """Interface to the CARLA simulator."""

    def __init__(self, host="localhost", port=2000, timeout=30,
                 sync_mode=True, fixed_delta=0.05, town="Town01"):
        self.host, self.port, self.timeout = host, port, timeout
        self.sync_mode, self.fixed_delta, self.town = sync_mode, fixed_delta, town
        self._client = self._world = self._ego_vehicle = None
        self._actors: List[Any] = []
        self._original_settings = None
        self._connected = False

    def connect(self):
        if not CARLA_AVAILABLE:
            raise ImportError("carla package not found")
        logger.info(f"Connecting to CARLA at {self.host}:{self.port}")
        self._client = carla.Client(self.host, self.port)
        self._client.set_timeout(self.timeout)
        self._world = self._client.load_world(self.town)
        self._original_settings = self._world.get_settings()
        if self.sync_mode:
            settings = self._world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = self.fixed_delta
            self._world.apply_settings(settings)
            self._client.get_trafficmanager(8000).set_synchronous_mode(True)
        self._connected = True
        logger.info(f"Connected to CARLA (map: {self._world.get_map().name})")

    def disconnect(self):
        self.cleanup_scenario()
        if self._original_settings and self._world:
            self._world.apply_settings(self._original_settings)
        self._connected = False

    def load_scenario(self, input_data: Dict[str, Any]):
        if not self._connected: self.connect()
        env = input_data.get("environment", {})
        self._set_weather(env.get("weather", "ClearNoon"))
        self._spawn_ego_vehicle(input_data.get("ego_vehicle", {}))
        for ac in input_data.get("actors", []): self._spawn_actor(ac)

    def cleanup_scenario(self):
        for a in self._actors:
            try:
                if a.is_alive: a.destroy()
            except: pass
        self._actors.clear()
        if self._ego_vehicle:
            try:
                if self._ego_vehicle.is_alive: self._ego_vehicle.destroy()
            except: pass
            self._ego_vehicle = None

    def tick(self):
        if self._world and self.sync_mode: self._world.tick()

    def apply_control(self, action: Dict[str, float]):
        if not self._ego_vehicle: return
        self._ego_vehicle.apply_control(carla.VehicleControl(
            throttle=float(action.get("throttle",0)), steer=float(action.get("steer",0)),
            brake=float(action.get("brake",0)), hand_brake=bool(action.get("hand_brake",False))))

    def get_ego_state(self) -> Optional[Dict[str, Any]]:
        if not self._ego_vehicle: return None
        t = self._ego_vehicle.get_transform()
        v = self._ego_vehicle.get_velocity()
        spd = (v.x**2 + v.y**2 + v.z**2)**0.5 * 3.6
        return {"x":t.location.x,"y":t.location.y,"z":t.location.z,
                "yaw":t.rotation.yaw,"speed":spd,"velocity_x":v.x,"velocity_y":v.y}

    def get_world(self): return self._world
    def get_ego_vehicle(self): return self._ego_vehicle

    def _spawn_ego_vehicle(self, config):
        bp = self._world.get_blueprint_library().find(config.get("type","vehicle.tesla.model3"))
        sp = config.get("spawn_point",{})
        if sp:
            tf = carla.Transform(carla.Location(x=sp.get("x",0),y=sp.get("y",0),z=sp.get("z",0.5)),
                                 carla.Rotation(yaw=sp.get("yaw",0)))
        else:
            pts = self._world.get_map().get_spawn_points()
            tf = random.choice(pts) if pts else carla.Transform()
        self._ego_vehicle = self._world.spawn_actor(bp, tf)

    def _spawn_actor(self, config):
        bp = self._world.get_blueprint_library().find(config.get("type","vehicle.audi.a2"))
        if bp.has_attribute("color"):
            bp.set_attribute("color", random.choice(bp.get_attribute("color").recommended_values))
        sp = config.get("spawn_point",{})
        tf = carla.Transform(carla.Location(x=sp.get("x",0),y=sp.get("y",0),z=sp.get("z",0.5)),
                             carla.Rotation(yaw=sp.get("yaw",0)))
        actor = self._world.try_spawn_actor(bp, tf)
        if actor:
            self._actors.append(actor)
            if config.get("autopilot") and hasattr(actor,"set_autopilot"): actor.set_autopilot(True)

    def _set_weather(self, name):
        presets = {"ClearNoon":carla.WeatherParameters.ClearNoon,
                   "CloudyNoon":carla.WeatherParameters.CloudyNoon,
                   "WetNoon":carla.WeatherParameters.WetNoon,
                   "HardRainNoon":carla.WeatherParameters.HardRainNoon,
                   "ClearSunset":carla.WeatherParameters.ClearSunset}
        self._world.set_weather(presets.get(name, carla.WeatherParameters.ClearNoon))
