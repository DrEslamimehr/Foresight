//
// branch_logger.cpp
//
// Implements the BranchLogger class defined in branch_logger.h.  The logger
// simply accumulates branch information in a vector; clients start a path
// before execution and call record_branch for each conditional branch that
// appears during the run.
//

#include "branch_logger.h"

namespace foresight {

void BranchLogger::start_path() {
    path_.clear();
}

void BranchLogger::record_branch(std::uint64_t id, bool taken,
                                 std::function<bool(const std::vector<int>&)> condition) {
    path_.push_back({id, taken, condition});
}

const std::vector<Branch>& BranchLogger::end_path() {
    return path_;
}

} // namespace foresight