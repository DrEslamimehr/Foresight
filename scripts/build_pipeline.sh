#!/bin/bash
set -e
cd "$(dirname "$0")/../sample_pipeline"
mkdir -p build && cd build && cmake .. && make -j$(nproc)
echo "Build complete."
