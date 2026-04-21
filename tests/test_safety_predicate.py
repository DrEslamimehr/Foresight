"""Tests for SafetyPredicate."""
from foresight.core.safety_predicate import SafetyPredicate, ExecutionTrace

def test_safe():
    pred = SafetyPredicate()
    ok, v = pred.evaluate(ExecutionTrace())
    assert ok and len(v) == 0

def test_collision():
    pred = SafetyPredicate()
    t = ExecutionTrace()
    t.collision_events = [{"timestep":10,"other_actor":"vehicle","intensity":50.0}]
    ok, v = pred.evaluate(t)
    assert not ok and v[0].violation_type == "collision"

def test_off_road():
    pred = SafetyPredicate(off_road_threshold=0.5)
    t = ExecutionTrace()
    t.off_road_events = [{"timestep":5,"distance":1.5}]
    ok, v = pred.evaluate(t)
    assert not ok and v[0].violation_type == "off_road"

def test_threshold():
    pred = SafetyPredicate(collision_threshold=10.0)
    t = ExecutionTrace()
    t.collision_events = [{"timestep":1,"intensity":5.0},{"timestep":2,"intensity":15.0}]
    ok, v = pred.evaluate(t)
    assert not ok and len(v) == 1
