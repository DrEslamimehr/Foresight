#include "controller.h"
#include "instrumentation.h"
#include <cmath>
#include <algorithm>

namespace foresight {
Controller::Controller(double lkp,double lki,double lkd,double okp,double oki,double okd)
    :lat_kp_(lkp),lat_ki_(lki),lat_kd_(lkd),lon_kp_(okp),lon_ki_(oki),lon_kd_(okd),
     lat_i_(0),lat_p_(0),lon_i_(0),lon_p_(0),dt_(0.05){}

ControlOutput Controller::compute(const State& ego, const PlanOutput& plan) {
    ControlOutput out;
    FORESIGHT_BRANCH("ctrl_emergency","emergency_brake==true",plan.emergency_brake,"emergency_brake:bool");
    if (plan.emergency_brake) { out.throttle=0; out.steer=0; out.brake=1; return out; }

    double dx=plan.target_x-ego.x, dy=plan.target_y-ego.y;
    double ae=std::atan2(dy,dx)-ego.yaw*M_PI/180.0;
    while(ae>M_PI) ae-=2*M_PI; while(ae<-M_PI) ae+=2*M_PI;
    lat_i_+=ae*dt_; double ld=(ae-lat_p_)/dt_; lat_p_=ae;
    out.steer=std::clamp(lat_kp_*ae+lat_ki_*lat_i_+lat_kd_*ld,-0.7,0.7);

    bool ls=std::abs(out.steer)>0.3;
    FORESIGHT_BRANCH("ctrl_large_steer","abs(steer)>0.3",ls,"steer:float");

    double se=plan.target_speed-ego.speed;
    lon_i_+=se*dt_; double sd=(se-lon_p_)/dt_; lon_p_=se;
    double lc=lon_kp_*se+lon_ki_*lon_i_+lon_kd_*sd;

    bool acc=lc>0;
    FORESIGHT_BRANCH("ctrl_accel_brake","lon_control>0",acc,"lon_control:float");
    if(acc){out.throttle=std::min(0.8,lc);out.brake=0;}
    else{out.throttle=0;out.brake=std::min(1.0,std::abs(lc));}

    bool hs=ego.speed>50.0;
    FORESIGHT_BRANCH("ctrl_high_speed","speed>50.0",hs,"speed:float");
    if(hs&&ls) out.throttle*=0.5;
    return out;
}
}
