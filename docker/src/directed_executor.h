//
// directed_executor.h
//
// Declares the DirectedExecutor class implementing a simplified version
// of the directed execution algorithm from the Foresight paper.  It
// traverses the space of program inputs by concretely executing the
// program, recording branch decisions, and then generating new inputs by
// negating individual branch conditions and solving the resulting path
// constraints【813249227232290†L118-L174】.
//

#ifndef FORESIGHT_DIRECTED_EXECUTOR_H
#define FORESIGHT_DIRECTED_EXECUTOR_H

#include <vector>
#include <queue>
#include <unordered_set>
#include <functional>
#include <string>

#include "branch_logger.h"

namespace foresight {

// A simple solver that attempts to satisfy a path constraint by
// enumerating a finite domain.  This is a placeholder for a more
// powerful SMT solver such as Z3; it is sufficient for small examples.
class NaiveSolver {
public:
    // Construct a solver with a given maximum absolute value for each
    // input variable.  Inputs are assumed to range from -max_abs to +max_abs.
    explicit NaiveSolver(int max_abs = 3);

    // Solve for a new input that satisfies the path constraints up to
    // index `flip_index`.  The branches before `flip_index` must
    // evaluate to the same taken/not‑taken values recorded in `path`.
    // At index `flip_index` the branch must evaluate to the opposite of
    // its recorded value.  Subsequent branches are unconstrained.  The
    // number of variables in the input vector is given by `input_size`.
    // Returns true if a satisfying assignment is found and stores the
    // result in `result`.  If no assignment is found, returns false.
    bool solve(const std::vector<Branch>& path,
               std::size_t flip_index,
               std::size_t input_size,
               std::vector<int>& result);

private:
    int max_abs_;
};

// Implements the directed execution algorithm.  The executor is
// parameterized by a function implementing the system under test (SUT),
// the number of input variables, and a solver for path constraints.  It
// maintains a queue of inputs to explore and a set of previously
// visited execution paths to avoid repetition.【813249227232290†L118-L174】
class DirectedExecutor {
public:
    // Construct a new executor.
    //
    // * `sut` – a function taking an input vector and a BranchLogger,
    //           returning true for safe executions and false for failures.
    // * `input_size` – the number of integer inputs expected by the SUT.
    // * `domain_max_abs` – the maximum absolute value used by the NaiveSolver.
    DirectedExecutor(std::function<bool(const std::vector<int>&, BranchLogger&)> sut,
                     std::size_t input_size,
                     int domain_max_abs = 3);

    // Run the directed execution algorithm starting from a seed input.
    // Returns a list of inputs that lead to failure (unsafe states).
    std::vector<std::vector<int>> run(const std::vector<int>& seed);

private:
    // Serialize a path to a string for membership tests in the visited set.
    static std::string encode_path(const std::vector<Branch>& path);

    std::function<bool(const std::vector<int>&, BranchLogger&)> sut_;
    std::size_t input_size_;
    NaiveSolver solver_;
};

} // namespace foresight

#endif // FORESIGHT_DIRECTED_EXECUTOR_H