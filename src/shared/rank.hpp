#ifndef TH04_SHARED_RANK_HPP
#define TH04_SHARED_RANK_HPP

// Difficulty ranks, shared by OP, MAIN and MAINE. The last member keeps the
// enum 16 bits wide under TC4J's -b-, as in the original code; a byte-sized
// enum changes how rank expressions are compiled.
#ifndef TH01_RANK_H
#define TH01_RANK_H

typedef enum {
	RANK_EASY,
	RANK_NORMAL,
	RANK_HARD,
	RANK_LUNATIC,

#if ((GAME != 1) && (GAME != 3))
	RANK_EXTRA,
#endif

	RANK_COUNT,

#if (GAME >= 4)
	RANK_SHOW_SETUP_MENU = 0xFF,
#endif

	_rank_t_FORCE_INT16 = 0x7FFF
} rank_t;

#define RANKS_CAPS { 	"EASY", "NORMAL", "HARD", "LUNATIC" }

#define RANKS_CAPS_CENTERED { 	" EASY ", 	"NORMAL", 	" HARD ", 	"LUNATIC" }

#endif

#endif
