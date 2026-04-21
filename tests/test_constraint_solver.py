"""Tests for the Z3 constraint solver."""
import pytest
from foresight.core.path_constraint import PathConstraint, Constraint
from foresight.executor.constraint_solver import ConstraintSolver

@pytest.fixture
def solver(): return ConstraintSolver(timeout=10000)

def test_simple_sat(solver):
    pc = PathConstraint()
    pc.add(Constraint("br_1","x > 10",True,{"x":"int"}))
    sol = solver.solve(pc)
    assert sol is not None and sol["x"] > 10

def test_unsat(solver):
    pc = PathConstraint()
    pc.add(Constraint("br_1","x > 10",True,{"x":"int"}))
    pc.add(Constraint("br_2","x < 5",True,{"x":"int"}))
    assert solver.solve(pc) is None

def test_real_valued(solver):
    pc = PathConstraint()
    pc.add(Constraint("br_1","speed > 30.0",True,{"speed":"float"}))
    pc.add(Constraint("br_2","speed < 60.0",True,{"speed":"float"}))
    sol = solver.solve(pc)
    assert sol is not None and 30.0 < sol["speed"] < 60.0

def test_generate_input(solver):
    sol = {"sensor_noise": 0.8}
    orig = {"input_sequence": [{"timestep":0,"sensor_noise":0.0,"wind":0.0,"friction":1.0}]}
    new = solver.generate_input(sol, orig)
    assert new["input_sequence"][0]["sensor_noise"] == 0.8
