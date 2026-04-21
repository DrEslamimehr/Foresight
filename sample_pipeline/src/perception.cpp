#include "perception.h"
#include "instrumentation.h"
#include <cmath>

namespace foresight {
Perception::Perception(double range, double fov) : range_(range), fov_(fov), counter_(0) {}

std::vector<Detection> Perception::detect(const State& ego, double sensor_noise) {
    std::vector<Detection> detections;
    bool high_noise = sensor_noise > 0.5;
    FORESIGHT_BRANCH("perc_noise_check", "sensor_noise > 0.5", high_noise, "sensor_noise:float");
    return detections;
}
}
