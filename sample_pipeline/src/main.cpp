/**
 * Foresight Sample AV Pipeline — C++17
 */
#include <iostream>
#include <fstream>
#include <string>
#include <cstring>
#include <cmath>
#include "perception.h"
#include "planner.h"
#include "controller.h"
#include "instrumentation.h"

struct Config { std::string input_file; std::string trace_file="output/traces/path.trace"; int max_steps=200; };

Config parse_args(int argc, char* argv[]) {
    Config c;
    for(int i=1;i<argc;++i){
        if(!std::strcmp(argv[i],"--input")&&i+1<argc) c.input_file=argv[++i];
        else if(!std::strcmp(argv[i],"--trace")&&i+1<argc) c.trace_file=argv[++i];
        else if(!std::strcmp(argv[i],"--max-steps")&&i+1<argc) c.max_steps=std::atoi(argv[++i]);
    }
    return c;
}

int main(int argc, char* argv[]) {
    Config cfg = parse_args(argc, argv);
    if(cfg.input_file.empty()){std::cerr<<"Usage: av_pipeline --input <file> [--trace <file>]"<<std::endl;return 1;}

    foresight::Instrumentation::init(cfg.trace_file);
    foresight::Perception perception(100.0, 120.0);
    foresight::Planner planner(5.0);
    foresight::Controller controller(1.0,0.01,0.1,0.5,0.01,0.05);

    foresight::State state={0,0,0,0};
    for(int s=0;s<cfg.max_steps;++s){
        auto det=perception.detect(state,0.0);
        auto plan=planner.plan(state,det);
        auto ctrl=controller.compute(state,plan);
        double dt=0.05;
        state.speed+=(ctrl.throttle-ctrl.brake)*50.0*dt;
        if(state.speed<0)state.speed=0;
        double yr=state.yaw*3.14159/180.0;
        state.x+=state.speed*cos(yr)*dt/3.6;
        state.y+=state.speed*sin(yr)*dt/3.6;
        state.yaw+=ctrl.steer*30.0*dt;
    }
    foresight::Instrumentation::finalize();
    std::cout<<"[Foresight] Done. Trace: "<<cfg.trace_file<<std::endl;
    return 0;
}
