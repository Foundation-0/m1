#!/bin/bash
set -e
./src/run.sh r1 "idle:30,cpu:45,idle:45"
./src/run.sh r2 "idle:15,gpu:60,idle:45"
./src/run.sh r3 "idle:15,mem:35,idle:25,cpu:25,idle:20"
./src/run.sh r4 "cpu:12,idle:20,gpu:18,idle:12,mem:14,cpu:12,idle:32"
