cmake_minimum_required(VERSION 3.10)
project(ForesightCpp)

# Enforce C++17 standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Define the foresight library from source files
add_library(foresight
    src/branch_logger.cpp
    src/directed_executor.cpp
    src/simulation.cpp
)

# Make headers available to targets depending on this library
target_include_directories(foresight PUBLIC src)

# Demo executable
add_executable(foresight_main src/main.cpp)
target_link_libraries(foresight_main foresight)

# Test executable
add_executable(test_foresight tests/test_foresight.cpp)
target_link_libraries(test_foresight foresight)