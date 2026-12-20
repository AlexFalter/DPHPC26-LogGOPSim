#pragma once

#include "SimulationEvents.hpp"
#include "simulators/utils/RadixActiveQueue.hpp"

// LogGOPSim's active queue, ordered by (time, ts); see RadixActiveQueue. The insertion stamp ts
// exists only under STRICT_ORDER, which LogGOPSim.cpp always defines.
using ActiveQueue = RadixActiveQueue<graph_node_properties>;
