#include "planner.h"
#include "instrumentation.h"
#include <cmath>
#include <limits>

namespace foresight {
Planner::Planner(double ed) : emergency_distance_(ed) {}

PlanOutput Planner::plan(const State& ego, const std::vector<Detection>& det) {
    PlanOutput out; out.target_x=ego.x+50; out.target_y=ego.y; out.target_speed=30; out.emergency_brake=false;
    double md = std::numeric_limits<double>::max();
    for (auto& d : det) if (d.distance < md) md = d.distance;

    bool em = md < emergency_distance_;
    FORESIGHT_BRANCH("plan_emergency", "min_dist < emergency_distance", em, "min_dist:float,emergency_distance:float");
    if (em) { out.target_speed=0; out.emergency_brake=true; }

    bool near = md < 30.0;
    FORESIGHT_BRANCH("plan_speed_reduce", "min_dist < 30.0", near, "min_dist:float");
    if (near && !em) out.target_speed *= (md / 30.0);
    return out;
}
}
