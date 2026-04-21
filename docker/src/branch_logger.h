//
// branch_logger.h
//
// This header defines the Branch and BranchLogger classes used to record
// branch decisions during a concrete execution.  Each branch stores a unique
// identifier, whether the branch was taken, and a function that can be
// re-evaluated on arbitrary inputs to check the corresponding condition.
//

#ifndef FORESIGHT_BRANCH_LOGGER_H
#define FORESIGHT_BRANCH_LOGGER_H

#include <vector>
#include <functional>
#include <cstdint>

namespace foresight {

// A single branch encountered during execution.
struct Branch {
    std::uint64_t id;  // unique identifier of the branch
    bool taken;        // true if the condition was true and branch taken, false otherwise
    // Condition is represented as a function of the entire input vector.  This function
    // should return the same result as the original branch condition when evaluated
    // on a full input vector.
    std::function<bool(const std::vector<int>&)> condition;
};

// BranchLogger collects a sequence of branches for one execution path.
class BranchLogger {
public:
    // Begin logging a new path. Clears any previously recorded branches.
    void start_path();
    
    // Record a branch decision.  The caller must supply an ID, whether
    // the condition was true (branch taken), and a function that evaluates
    // the condition on arbitrary inputs.
    void record_branch(std::uint64_t id, bool taken,
                       std::function<bool(const std::vector<int>&)> condition);
    
    // Finish logging and return a reference to the recorded branches.
    const std::vector<Branch>& end_path();

private:
    std::vector<Branch> path_;
};

} // namespace foresight

#endif // FORESIGHT_BRANCH_LOGGER_H