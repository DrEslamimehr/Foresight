"""Tests for the autonomous driving pipeline."""
from foresight.pipeline.pipeline import AutonomousPipeline

def test_step():
    p = AutonomousPipeline()
    p.set_waypoints([{"x":100,"y":0}])
    a = p.step({"x":0,"y":0,"yaw":0,"speed":0}, [])
    assert 0 <= a["throttle"] <= 1 and "steer" in a and "brake" in a

def test_branch_logging():
    p = AutonomousPipeline()
    p.set_waypoints([{"x":50,"y":0}])
    p.step({"x":0,"y":0,"yaw":0,"speed":20}, [])
    c = AutonomousPipeline.get_last_constraints()
    assert len(c) > 0 and all("branch_id" in x for x in c)

def test_emergency():
    p = AutonomousPipeline(emergency_brake_distance=10.0)
    p.set_waypoints([{"x":100,"y":0}])
    a = p.step({"x":0,"y":0,"yaw":0,"speed":30}, [{"x":3,"y":0,"type":"vehicle","speed":0}])
    assert a["brake"] > 0
