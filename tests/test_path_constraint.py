"""Tests for PathConstraint and Constraint classes."""
import pytest
from foresight.core.path_constraint import PathConstraint, Constraint

def test_constraint_creation():
    c = Constraint(branch_id="br_1", condition="x > 10", taken=True, variables={"x":"int"})
    assert c.branch_id == "br_1" and c.taken is True

def test_constraint_negate():
    c = Constraint(branch_id="br_1", condition="x > 10", taken=True)
    neg = c.negate()
    assert neg.taken is False and neg.branch_id == "br_1"

def test_path_signature():
    pc1 = PathConstraint()
    pc1.add(Constraint("br_1","x>10",True)); pc1.add(Constraint("br_2","y<5",False))
    pc2 = PathConstraint()
    pc2.add(Constraint("br_1","x>10",True)); pc2.add(Constraint("br_2","y<5",False))
    assert pc1.signature() == pc2.signature()
    pc3 = PathConstraint()
    pc3.add(Constraint("br_1","x>10",False)); pc3.add(Constraint("br_2","y<5",False))
    assert pc1.signature() != pc3.signature()

def test_negate_at():
    pc = PathConstraint()
    pc.add(Constraint("br_1","x>10",True))
    pc.add(Constraint("br_2","y<5",True))
    pc.add(Constraint("br_3","z==0",False))
    negated = pc.negate_at(1)
    assert len(negated) == 2
    assert negated[0].taken is True and negated[1].taken is False

def test_serialization():
    pc = PathConstraint()
    pc.add(Constraint("br_1","x>10",True,{"x":"int"}))
    restored = PathConstraint.from_json(pc.to_json())
    assert len(restored) == 1 and restored[0].branch_id == "br_1"
