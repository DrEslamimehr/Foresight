cmake_minimum_required(VERSION 3.16)
project(av_pipeline VERSION 1.0.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(av_pipeline
    src/main.cpp
    src/perception.cpp
    src/planner.cpp
    src/controller.cpp
    src/instrumentation.cpp
)
target_include_directories(av_pipeline PRIVATE src)
install(TARGETS av_pipeline DESTINATION bin)
