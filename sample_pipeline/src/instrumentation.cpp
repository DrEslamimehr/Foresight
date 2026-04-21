#include "instrumentation.h"
#include <iostream>

namespace foresight {
std::ofstream Instrumentation::trace_stream_;
bool Instrumentation::initialized_ = false;

void Instrumentation::init(const std::string& trace_file) {
    trace_stream_.open(trace_file, std::ios::out | std::ios::trunc);
    if (!trace_stream_.is_open()) {
        std::cerr << "[Foresight] WARNING: Could not open trace file: " << trace_file << std::endl;
        return;
    }
    initialized_ = true;
    trace_stream_ << "# Foresight Branch Trace" << std::endl;
    trace_stream_ << "# Format: branch_id|condition|taken|variables|source" << std::endl;
}

void Instrumentation::finalize() {
    if (initialized_ && trace_stream_.is_open()) { trace_stream_.flush(); trace_stream_.close(); }
    initialized_ = false;
}

void Instrumentation::log_branch(const std::string& id, const std::string& cond,
                                 bool taken, const std::string& vars, const std::string& src) {
    if (!initialized_ || !trace_stream_.is_open()) return;
    trace_stream_ << id << "|" << cond << "|" << (taken?"true":"false") << "|" << vars << "|" << src << std::endl;
}
}
