#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
${CXX:-c++} -std=c++17 -O2 -Wall -Wextra src/solver.cpp -o build/solver
python3 -m unittest discover -s tests -v
