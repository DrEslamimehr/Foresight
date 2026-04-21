"""Tests for PriorityInputQueue."""
import pytest
from foresight.core.priority_queue import PriorityInputQueue

def test_push_pop():
    q = PriorityInputQueue()
    q.push("a", {"depth":1,"target_branches":set(),"negated_branch":""})
    q.push("b", {"depth":5,"target_branches":set(),"negated_branch":""})
    assert not q.is_empty() and len(q) == 2
    q.pop(); q.pop()
    assert q.is_empty()

def test_empty():
    q = PriorityInputQueue()
    with pytest.raises(IndexError): q.pop()

def test_novelty():
    q = PriorityInputQueue(alpha=0.0, beta=1.0, gamma=0.0)
    q.push("novel",{"depth":1,"target_branches":{"new"},"negated_branch":""})
    q.update_coverage({"old"})
    q.push("known",{"depth":1,"target_branches":{"old"},"negated_branch":""})
    assert q.pop() == "novel"

def test_safety():
    q = PriorityInputQueue(alpha=0.0, beta=0.0, gamma=1.0)
    q.set_safety_critical_branches({"br_s"})
    q.push("safe",{"depth":1,"target_branches":set(),"negated_branch":"br_s"})
    q.push("norm",{"depth":1,"target_branches":set(),"negated_branch":"other"})
    assert q.pop() == "safe"
