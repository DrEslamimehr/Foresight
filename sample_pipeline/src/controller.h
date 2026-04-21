#pragma once
#include "planner.h"

namespace foresight {
struct ControlOutput { double throttle, steer, brake; };

class Controller {
public:
    Controller(double lkp, double lki, double lkd, double okp, double oki, double okd);
    ControlOutput compute(const State& ego, const PlanOutput& plan);
private:
    double lat_kp_,lat_ki_,lat_kd_,lon_kp_,lon_ki_,lon_kd_;
    double lat_i_,lat_p_,lon_i_,lon_p_,dt_;
};
}
