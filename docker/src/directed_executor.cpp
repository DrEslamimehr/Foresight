//
// directed_executor.cpp
//
// Implements the DirectedExecutor and NaiveSolver classes declared
// in directed_executor.h.  The DirectedExecutor orchestrates the
// directed execution algorithm: it maintains a work queue of inputs
// to explore, executes the system under test on each input, records
// branch decisions, and uses the solver to generate new inputs by
// flipping individual branch conditions【813249227232290†L118-L174】.
//

#include "directed_executor.h"
#include <sstream>

namespace foresight {

// NaiveSolver implementation
NaiveSolver::NaiveSolver(int max_abs) : max_abs_(max_abs) {}

bool NaiveSolver::solve(const std::vector<Branch>& path,
                        std::size_t flip_index,
                        std::size_t input_size,
                        std::vector<int>& result)
{
    // Allocate the result vector to the desired size
    result.assign(input_size, 0);

    // Helper to recursively enumerate all assignments in the domain.  Returns true
    // as soon as a satisfying assignment is found and stores it in `result`.
    std::function<bool(std::size_t)> enumerate = [&](std::size_t idx) -> bool {
        if (idx == input_size) {
            // At a complete assignment; evaluate constraints up to flip_index.
            // All branches before flip_index must match recorded decisions.
            for (std::size_t i = 0; i < path.size() && i <= flip_index; ++i) {
                bool cond_val = path[i].condition(result);
                if (i < flip_index) {
                    // Must match recorded decision
                    if (cond_val != path[i].taken) {
                        return false;
                    }
                } else if (i == flip_index) {
                    // Must be negation of recorded decision
                    if (cond_val == path[i].taken) {
                        return false;
                    }
                }
            }
            return true;
        }
        for (int v = -max_abs_; v <= max_abs_; ++v) {
            result[idx] = v;
            if (enumerate(idx + 1)) {
                return true;
            }
        }
        return false;
    };
    return enumerate(0);
}

// DirectedExecutor implementation
DirectedExecutor::DirectedExecutor(std::function<bool(const std::vector<int>&, BranchLogger&)> sut,
                                   std::size_t input_size,
                                   int domain_max_abs)
    : sut_(std::move(sut)),
      input_size_(input_size),
      solver_(domain_max_abs) {}

std::string DirectedExecutor::encode_path(const std::vector<Branch>& path) {
    std::ostringstream oss;
    for (const auto& b : path) {
        oss << b.id << ":" << (b.taken ? "1" : "0") << ",";
    }
    return oss.str();
}

std::vector<std::vector<int>> DirectedExecutor::run(const std::vector<int>& seed) {
    std::queue<std::vector<int>> Q;
    std::unordered_set<std::string> visited;
    std::vector<std::vector<int>> failures;

    Q.push(seed);

    while (!Q.empty()) {
        std::vector<int> input = Q.front();
        Q.pop();

        BranchLogger logger;
        bool safe = sut_(input, logger);
        const auto& path = logger.end_path();

        // Encode path for the visited set
        std::string key = encode_path(path);
        if (!visited.insert(key).second) {
            // Path already explored; skip
            continue;
        }

        if (!safe) {
            // Failure found; record the input and continue searching other paths
            failures.push_back(input);
            continue;
        }

        // For each branch in the path, flip it and attempt to find a satisfying assignment
        for (std::size_t j = 0; j < path.size(); ++j) {
            std::vector<int> new_input;
            bool sat = solver_.solve(path, j, input_size_, new_input);
            if (sat) {
                Q.push(new_input);
            }
        }
    }
    return failures;
}

} // namespace foresight