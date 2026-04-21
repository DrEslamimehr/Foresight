#pragma once
#include <vector>
#include <string>

namespace foresight {
struct State { double x, y, yaw, speed; };
struct Detection { int id; std::string type; double x, y, distance, bearing, confidence; };

class Perception {
public:
    Perception(double range = 100.0, double fov = 120.0);
    std::vector<Detection> detect(const State& ego, double sensor_noise);
private:
    double range_, fov_;
    int counter_;
};
}
