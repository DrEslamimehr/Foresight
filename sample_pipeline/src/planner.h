#pragma once
#include "perception.h"
#include <vector>

namespace foresight {
struct PlanOutput { double target_x, target_y, target_speed; bool emergency_brake; };

class Planner {
public:
    Planner(double emergency_distance = 5.0);
    PlanOutput plan(const State& ego, const std::vector<Detection>& detections);
private:
    double emergency_distance_;
};
}
