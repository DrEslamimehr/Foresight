//
// simulation.h
//
// Declares a simple System Under Test (SUT) to demonstrate the directed
// execution framework.  The SUT operates on a vector of integers and
// contains several conditional branches.  A safety predicate returns
// false if an unsafe state is reached.  The caller is responsible for
// supplying a BranchLogger instance to record branch decisions.
//

#ifndef FORESIGHT_SIMULATION_H
#define FORESIGHT_SIMULATION_H

#include <vector>
#include "branch_logger.h"

namespace foresight {

// Runs the example simulation on the provided input.  Each element in
// `input` corresponds to a different sensor or control signal.  The
// function returns true if the execution was safe, or false if a
// failure occurred.  Branch decisions are recorded in `logger`.
bool run_simulation(const std::vector<int>& input, BranchLogger& logger);

} // namespace foresight

#endif // FORESIGHT_SIMULATION_H