#include "src/shared/platform/x86.hpp"
#include "src/shared/platform/pc98.hpp"

extern unsigned char __seg *nopoly_B;

#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01
#include "src/op/music/nopoly_put.inl"
#pragma codeseg
