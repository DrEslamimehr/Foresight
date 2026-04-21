//
// test_foresight.cpp
//
// Minimal test harness to validate the core functionality of the
// directed execution implementation.  It invokes the DirectedExecutor
// on the example simulation and checks that at least one failure
// input is discovered.  Since this project does not depend on any
// unit testing framework, assertions are used for validation.  To run
// the tests, build the `test_foresight` target and execute it.
//

#include <cassert>
#include <vector>
#include <iostream>

#include "directed_executor.h"
#include "simulation.h"

using namespace foresight;

int main() {
    // Set up the directed executor with the example simulation
    DirectedExecutor executor(
        [](const std::vector<int>& input, BranchLogger& logger) {
            return run_simulation(input, logger);
        },
        /*input_size=*/2,
        /*domain_max_abs=*/3);

    // Choose a seed input that triggers a safe path
    std::vector<int> seed = {1, 1};

    // Run directed execution
    std::vector<std::vector<int>> failures = executor.run(seed);

    // We expect to find at least one failure input; otherwise the algorithm
    // is not exploring correctly
    assert(!failures.empty() && "No failure inputs discovered");

    std::cout << "Test passed: discovered " << failures.size() << " failure(s).\n";
    return 0;
}