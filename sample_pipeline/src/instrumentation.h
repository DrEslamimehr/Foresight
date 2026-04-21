#pragma once
/**
 * Foresight Instrumentation API
 * Trace format: branch_id|condition|taken|variables|source_location
 */
#include <string>
#include <fstream>

#define FORESIGHT_BRANCH(id, condition, taken, vars) \
    foresight::Instrumentation::log_branch(id, condition, taken, vars, \
        std::string(__FILE__) + ":" + std::to_string(__LINE__))

namespace foresight {
class Instrumentation {
public:
    static void init(const std::string& trace_file);
    static void finalize();
    static void log_branch(const std::string& branch_id, const std::string& condition,
                           bool taken, const std::string& variables,
                           const std::string& source_location);
private:
    static std::ofstream trace_stream_;
    static bool initialized_;
};
}
