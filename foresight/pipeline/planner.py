"""Planning Module — A* path planner with cost map."""

from __future__ import annotations
import heapq
import math
import logging
from dataclasses import dataclass, field
from typing import Dict, Any, List, Tuple

from foresight.pipeline.perception import DetectedObject

logger = logging.getLogger("foresight.pipeline.planner")

@dataclass
class Waypoint:
    x: float; y: float; speed: float = 30.0

@dataclass
class PlannerOutput:
    target_x: float; target_y: float; target_speed: float
    path: List[Tuple[float,float]] = field(default_factory=list)
    emergency_brake: bool = False


class AStarPlanner:
    _branch_log: List[Dict[str, Any]] = []

    def __init__(self, emergency_brake_distance=5.0, grid_res=1.0, grid_size=100, obs_cost=100.0, obs_radius=5.0):
        self.emergency_brake_distance = emergency_brake_distance
        self.grid_res, self.grid_size = grid_res, grid_size
        self.obs_cost, self.obs_radius = obs_cost, obs_radius
        self._waypoints: List[Waypoint] = []
        self._wp_idx = 0

    def set_waypoints(self, waypoints):
        self._waypoints = [Waypoint(x=w["x"],y=w["y"],speed=w.get("speed",30.0)) for w in waypoints]
        self._wp_idx = 0

    def plan(self, ego_state, detected_objects):
        ex, ey, espd = ego_state.get("x",0), ego_state.get("y",0), ego_state.get("speed",0)
        if self._wp_idx >= len(self._waypoints):
            return PlannerOutput(ex, ey, 0, emergency_brake=True)
        wp = self._waypoints[self._wp_idx]
        d2wp = math.sqrt((wp.x-ex)**2 + (wp.y-ey)**2)

        self._log("plan_wp_reached", "dist < 5.0", d2wp < 5.0, {"dist":"float"})
        if d2wp < 5.0:
            self._wp_idx += 1
            if self._wp_idx >= len(self._waypoints):
                return PlannerOutput(ex, ey, 0.0)
            wp = self._waypoints[self._wp_idx]

        min_d = min((o.distance for o in detected_objects), default=float("inf"))
        em = min_d < self.emergency_brake_distance
        self._log("plan_emergency", f"min_dist < {self.emergency_brake_distance}", em, {"min_dist":"float"})
        if em: return PlannerOutput(ex, ey, 0.0, emergency_brake=True)

        near = min_d < 30.0
        self._log("plan_speed_reduce", "min_dist < 30.0", near, {"min_dist":"float"})
        tgt_spd = wp.speed * min(1.0, min_d/30.0) if near else wp.speed

        path = self._astar((ex,ey),(wp.x,wp.y), detected_objects)
        return PlannerOutput(wp.x, wp.y, tgt_spd, path)

    def _astar(self, start, goal, obstacles):
        gs = self.grid_size
        def to_g(x,y): return (max(0,min(gs-1,int((x-start[0])/self.grid_res)+gs//2)),
                               max(0,min(gs-1,int((y-start[1])/self.grid_res)+gs//2)))
        def from_g(gx,gy): return ((gx-gs//2)*self.grid_res+start[0],(gy-gs//2)*self.grid_res+start[1])
        obs_cells = set()
        for o in obstacles:
            r = int(self.obs_radius/self.grid_res); oc = to_g(o.x,o.y)
            for dx in range(-r,r+1):
                for dy in range(-r,r+1):
                    c = (oc[0]+dx,oc[1]+dy)
                    if 0<=c[0]<gs and 0<=c[1]<gs: obs_cells.add(c)
        sg, gg = to_g(*start), to_g(*goal)
        heap = [(0, sg)]; came = {}; g = {sg:0}
        nb = [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
        while heap:
            _, cur = heapq.heappop(heap)
            if cur == gg:
                path = []
                while cur in came: path.append(from_g(*cur)); cur = came[cur]
                return path[::-1]
            for dx,dy in nb:
                n = (cur[0]+dx, cur[1]+dy)
                if not (0<=n[0]<gs and 0<=n[1]<gs): continue
                mc = math.sqrt(dx*dx+dy*dy)*self.grid_res + (self.obs_cost if n in obs_cells else 0)
                tg = g[cur] + mc
                if tg < g.get(n, float("inf")):
                    came[n] = cur; g[n] = tg
                    heapq.heappush(heap, (tg+math.sqrt((n[0]-gg[0])**2+(n[1]-gg[1])**2), n))
        return [goal]

    @classmethod
    def _log(cls, bid, cond, taken, variables):
        cls._branch_log.append({"branch_id":bid,"condition":cond,"taken":taken,"variables":variables,"source":"planner.py"})
    @classmethod
    def get_branch_log(cls): return list(cls._branch_log)
    @classmethod
    def clear_branch_log(cls): cls._branch_log.clear()
