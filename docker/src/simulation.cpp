//
// simulation.cpp
//
// Implements a simple System Under Test (SUT) for demonstration purposes.
// The SUT accepts a vector of integers as input and makes decisions based
// on those values.  It records branch decisions via the supplied
// BranchLogger.  The safety predicate flags an unsafe state when
// certain conditions are met.
//

#include "simulation.h"

namespace foresight {

bool run_simulation(const std::vector<int>& input, BranchLogger& logger) {
    // Ensure the logger is fresh for this execution
    logger.start_path();

    // Guard against missing inputs
    int x = 0;
    int y = 0;
    if (!input.empty()) {
        x = input[0];
    }
    if (input.size() > 1) {
        y = input[1];
    }

    // Branch 1: check if the first input is positive
    bool c1 = (x > 0);
    // Condition function capturing the relationship on full input vector
    auto cond1 = [](const std::vector<int>& v) { return v.size() > 0 && v[0] > 0; };
    logger.record_branch(1, c1, cond1);

    if (c1) {
        // Branch 2: check if second input is less than 5
        bool c2 = (y < 5);
        auto cond2 = [](const std::vector<int>& v) { return v.size() > 1 && v[1] < 5; };
        logger.record_branch(2, c2, cond2);
        if (c2) {
            // Safe path: no failure encountered
            logger.end_path();
            return true;
        } else {
            // Unsafe state: second input is too large
            logger.end_path();
            return false;
        }
    } else {
        // Branch 3: check combined condition on inputs
        bool c3 = ((x + y) > 0);
        auto cond3 = [](const std::vector<int>& v) { return v.size() > 1 && (v[0] + v[1]) > 0; };
        logger.record_branch(3, c3, cond3);
        if (c3) {
            // Safe path
            logger.end_path();
            return true;
        } else {
            // Unsafe state
            logger.end_path();
            return false;
        }
    }
}

} // namespace foresight