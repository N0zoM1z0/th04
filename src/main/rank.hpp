#ifndef TH04_MAIN_RANK_HPP
#define TH04_MAIN_RANK_HPP

#include "src/shared/platform/abi.hpp"

#include "src/shared/rank.hpp"

extern unsigned char rank;

extern "C" {
int TH04_PASCAL select_for_rank(
	int for_easy, int for_normal, int for_hard, int for_lunatic
);
}

#endif
