//
// main.cpp
//
// Entry point for running the demonstration of the directed execution
// algorithm.  It constructs a DirectedExecutor around a sample
// simulation and executes it starting from a seed input.  Discovered
// failure-inducing inputs are printed to stdout.
//

#include <iostream>
#include <vector>

#include "directed_executor.h"
#include "simulation.h"

using namespace foresight;

int main() {
    // Number of input variables expected by the simulation
    const std::size_t input_size = 2;

    // Construct the directed executor around our example simulation
    DirectedExecutor executor(
        [](const std::vector<int>& input, BranchLogger& logger) {
            return run_simulation(input, logger);
        },
        input_size,
        /*domain_max_abs=*/3);

    // Seed input: a valid scenario that we expect to be safe
    std::vector<int> seed = {1, 1};

    // Run the directed execution algorithm
    std::vector<std::vector<int>> failures = executor.run(seed);

    // Print results
    std::cout << "Directed execution finished. Found " << failures.size() << " failure(s).\n";
    for (const auto& f : failures) {
        std::cout << "Failure input:";
        for (int v : f) {
            std::cout << " " << v;
        }
        std::cout << "\n";
    }

    return 0;
}