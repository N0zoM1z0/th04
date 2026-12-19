// OP's configuration, game start, main menu and main(): one translation
// unit, as in the original, whose code runs from cfg_load() to main(). Its
// near calls and the word-aligned switch tables after -a2 depend on this
// composition.
#include <conio.h>
#include <process.h>
#include <stddef.h>
#include <string.h>

#include "src/shared/platform/types.hpp"
#include "src/shared/config/resident.hpp"
#include "src/shared/core/game_init.hpp"
#include "src/shared/formats/cdg.hpp"
#include "src/shared/formats/pi.hpp"
#include "src/op/formats/cdg_put_nocolors.hpp"
#include "src/shared/hardware/frame_delay.hpp"
#include "src/shared/hardware/graphics.hpp"
#include "src/shared/hardware/grcg.hpp"
#include "src/shared/hardware/input.hpp"
#include "src/shared/hardware/putsa.hpp"
#include "src/shared/runtime/api.hpp"
#include "src/shared/sound/api.hpp"
#include "src/op/title/cdg_slots.hpp"

typedef void (near pascal *near menu_render_t)(int, vc2);
extern bool extra_unlocked;
extern const char far *MENU_DESC[26];
extern size_t mem_assign_paras;

bool16 near playchar_menu(void);
void near setup_menu(void);
void near zunsoft_animate(void);
void near op_animate(void);
void near cleardata_and_regist_view_sprites_load(void);
void near regist_view_menu(void);
void near musicroom_menu(void);
void near main_cdg_load(void);
void near main_cdg_free(void);
void game_exit(void);
void game_exit_to_dos(void);
void far pascal egc_copy_rect_1_to_0_16(int, int, int, int);

// Configuration
// -------------

struct cfg_options_t {
	int8_t rank;
	int8_t lives;
	int8_t bombs;
	int8_t bgm_mode;
	int8_t se_mode;
	int8_t turbo_mode;

	int8_t sum(void) const {
		return (rank + lives + bombs + bgm_mode + se_mode + turbo_mode);
	}
};

struct cfg_t {
	cfg_options_t opts;
	resident_t __seg *resident_ptr;
	int8_t debug;
	int8_t opts_sum;
};

static char CFG_FN[] = "MIKO.CFG";

static inline resident_t __seg* cfg_load_and_set_resident(
	cfg_t& cfg, const char* fn
)
{
	file_ropen(fn);
	file_read(&cfg, sizeof(cfg));
	file_close();

	resident_t __seg *resident_seg = cfg.resident_ptr;
	resident = resident_seg;
	return resident_seg;
}

inline void cfg_options_update_from_resident(cfg_options_t &opts)
{
	opts.rank = resident->rank;
	opts.lives = resident->cfg_lives;
	opts.bombs = resident->cfg_bombs;
	opts.bgm_mode = resident->bgm_mode;
	opts.se_mode = resident->se_mode;
	opts.turbo_mode = resident->turbo_mode;
}

#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01
#include "src/op/config/cfg_load.inl"
#include "src/op/config/cfg_save.inl"
#include "src/op/config/cfg_save_exit.inl"

// Game start
// ----------

enum { PLAYCHAR_REIMU = 0, PLAYCHAR_MARISA = 1 };
enum { SHOTTYPE_A = 0, SHOTTYPE_B = 1 };
static const int STAGE_EXTRA = 6;

static char BINARY_MAIN[] = "main";
static char BINARY_DEB[] = "deb";

// Keep the historical private data symbols while naming their roles at each
// use site.
#define GAMEPLAY_BINARY BINARY_MAIN
#define DEBUG_GAMEPLAY_BINARY BINARY_DEB

inline void resident_set_demo(int stage, int playchar, int shottype) {
	// stage_ascii selects the stage resources loaded by MAIN, while demo_stage
	// is copied into the live numeric stage after MAIN recognizes demo mode.
	resident->playchar_ascii = '0' + playchar;
	resident->stage_ascii = '0' + stage;
	resident->shottype = shottype;
	resident->demo_stage = stage;
}

inline void op_exit_into_main(bool fade_out_bgm, bool allow_debug) {
	// This is the demo counterpart of start_game()'s overlay handoff. Assets and
	// configuration belong to OP; the resident run contract belongs to ZUN.COM.
	main_cdg_free();
	cfg_save();
	gaiji_restore();
	if(fade_out_bgm) {
		snd_kaja_func(KAJA_SONG_FADE, 10);
	}
	game_exit();
	// A successful execl() replaces OP. The caller has no post-handoff work.
	if(!allow_debug || !resident->debug) {
		execl(GAMEPLAY_BINARY, GAMEPLAY_BINARY, nullptr);
	} else {
		execl(DEBUG_GAMEPLAY_BINARY, DEBUG_GAMEPLAY_BINARY, nullptr);
	}
}

#include "src/op/start/start_game.inl"
#include "src/op/start/start_extra.inl"
#include "src/op/main/start_demo.inl"

// Main menu
// ---------

// The original compiled the menus with word alignment: a switch table that
// would start at an odd offset gets a 00h byte in front of it.
#pragma option -a2

// OP installs the resident pointer from MIKO.CFG before it enters the menu.
resident_t far *resident;

int8_t menu_sel = 0;
bool quit = false;
int8_t in_option = 0;
int8_t main_menu_unused_1 = 1;
menu_render_t menu_unput_and_put;

enum main_choice_t {
	MC_GAME, MC_EXTRA, MC_REGIST_VIEW, MC_MUSICROOM, MC_OPTION, MC_QUIT,
	MC_COUNT
};
enum option_choice_t {
	OC_RANK, OC_LIVES, OC_BOMBS, OC_BGM, OC_SE, OC_TURBO_OR_SLOW,
	OC_RESET, OC_QUIT, OC_COUNT
};
enum { RANK_EASY = 0, RANK_NORMAL = 1, RANK_LUNATIC = 3 };
enum { RANK_SHOW_SETUP_MENU = 0xff };
enum { CFG_LIVES_DEFAULT = 3, CFG_LIVES_MAX = 6 };
enum { CFG_BOMBS_DEFAULT = 2, CFG_BOMBS_MAX = 2 };

static const int LABEL_W = 96;
static const int LABEL_H = 16;
static const int CURSOR_W = 32;
static const int MENU_TOP = 224;
static const int COMMAND_LEFT = (RES_X - LABEL_W) / 2;
static const int COMMAND_H = LABEL_H + 4;
static const int COMMAND_CURSOR_LEFT_LEFT = COMMAND_LEFT - CURSOR_W / 2;
static const int COMMAND_CURSOR_RIGHT_LEFT = COMMAND_LEFT + LABEL_W - CURSOR_W / 2;
static const int COMMAND_CURSOR_LEFT_RIGHT_DISTANCE =
    COMMAND_CURSOR_RIGHT_LEFT - COMMAND_CURSOR_LEFT_LEFT;
static const int MENU_MAIN_LEFT = COMMAND_CURSOR_LEFT_LEFT;
static const int MENU_MAIN_W = COMMAND_CURSOR_RIGHT_LEFT + CURSOR_W - MENU_MAIN_LEFT;
static const int MENU_OPTION_LEFT = (RES_X - LABEL_W * 2) / 2;
static const int OPTION_LABEL_LEFT = MENU_OPTION_LEFT;
static const int OPTION_VALUE_LEFT = OPTION_LABEL_LEFT + LABEL_W;
static const int OPTION_CURSOR_LEFT_LEFT = OPTION_LABEL_LEFT;
static const int OPTION_CURSOR_RIGHT_LEFT = OPTION_VALUE_LEFT + LABEL_W - CURSOR_W;
static const int MENU_OPTION_W = OPTION_CURSOR_RIGHT_LEFT + CURSOR_W - MENU_OPTION_LEFT;
static const int DESC_TOP = RES_Y - GLYPH_H;
static const vc2 COL_INACTIVE = 1;
static const vc2 COL_ACTIVE = 8;
static const vc2 COL_LOCKED = 12;
static const vc2 COL_DESC = 15;
static const char MENU_MAIN_BG_FN[] = "op1.pi";
static const char BGM_MENU_MAIN_FN[] = "op";

inline screen_y_t main_choice_top(int sel) { return MENU_TOP + sel * COMMAND_H; }
inline screen_y_t option_choice_top(option_choice_t sel) {
    return (sel >= OC_QUIT)
        ? MENU_TOP + OC_RESET * LABEL_H + (sel - OC_RESET) * COMMAND_H
        : MENU_TOP + sel * LABEL_H;
}

#define command_put(top, slot) cdg_put_nocolors_8(COMMAND_LEFT, top, slot)
#define option_label_put(sel, slot) \
    cdg_put_nocolors_8(OPTION_LABEL_LEFT, option_choice_top(sel), slot)
#define option_value_put(sel, slot) \
    cdg_put_nocolors_8(OPTION_VALUE_LEFT, option_choice_top(sel), slot)
#define desc_unput_and_put(desc_id) { \
    egc_copy_rect_1_to_0_16(0, DESC_TOP, RES_X, GLYPH_H); \
    graph_putsa_fx_func = FX_WEIGHT_BOLD; \
    graph_putsa_fx(RES_X - GLYPH_FULL_W - strlen(MENU_DESC[desc_id]) * GLYPH_HALF_W, \
                    DESC_TOP, COL_DESC, MENU_DESC[desc_id]); \
}

#define menu_update_vertical(input, count) { \
    if((input) & INPUT_UP) menu_sel_update_and_render((count) - 1, -1); \
    if((input) & INPUT_DOWN) menu_sel_update_and_render((count) - 1, 1); \
}
#define menu_init(initialized, allowed, count, render, left, width, bottom) { \
    allowed = false; \
    egc_copy_rect_1_to_0_16(left, MENU_TOP, (width) + 32, \
                             (bottom) + 24 - MENU_TOP); \
    for(int i = 0; i < (count); i++) { \
        render(i, (menu_sel == i) ? COL_ACTIVE : COL_INACTIVE); \
    } \
    menu_unput_and_put = render; \
    initialized = true; \
    allowed = false; \
}
// ZUN's ring macros. Each spelling affects TC4J's code: the increment is a
// separate statement, and the _ge_ variant compares with (max + 1).
#define ring_inc_range(val, ring_min, ring_max) { \
	(val)++; \
	if((val) > (ring_max)) { \
		(val) = (ring_min); \
	} \
}
#define ring_inc_ge_range(val, ring_min, ring_max) { \
	(val)++; \
	if((val) >= ((ring_max) + 1)) { \
		(val) = (ring_min); \
	} \
}
#define ring_dec_range(val, ring_min, ring_max) { \
	if(val == (ring_min)) { \
		(val) = ((ring_max) + 1); \
	} \
	(val)--; \
}

inline void return_from_other_screen_to_main(bool& initialized, int sel) {
    graph_accesspage(1);
    pi_fullres_load_palette_apply_put_free(0, MENU_MAIN_BG_FN);
    graph_copy_page(0);
    palette_100();
    initialized = false;
    in_option = false;
    menu_sel = sel;
}

inline void return_from_option_to_main(bool& initialized) {
    initialized = false;
    menu_sel = MC_OPTION;
    in_option = false;
}

inline void snd_redetermine_modes_and_restart_bgm(bool) {
    snd_kaja_func(KAJA_SONG_STOP, 0);
    snd_determine_modes(resident->bgm_mode, resident->se_mode);
    snd_load(BGM_MENU_MAIN_FN, SND_LOAD_SONG);
    snd_kaja_func(KAJA_SONG_PLAY, 0);
}

#include "src/op/main/main_unput_and_put.inl"
#include "src/op/main/option_unput_and_put.inl"
#include "src/op/main/menu_sel_update.inl"
#include "src/op/main/main_update_and_render.inl"
#include "src/op/main/option_update_and_render.inl"

// main()
// ------

static const unsigned char OP_AND_END_PF_FN[] = "\x8c\xb6\x91z\x8b\xbd" "ed.dat";
static const char GAIJI_FN[] = "GAMEFT.bft";
static const char SE_FN[] = "miko";
static const char MEMORY_INSUFFICIENT[] = "\012\213\363\202\253\203\201\203\202\203\212\225s\221\253\202\305\202\267\201B\203\201\203\202\203\212\213\363\202\253\202\360\221\235\202\342\202\265\202\304\202\251\202\347\216\300\215s\202\265\202\304\202\313\012";

#define input_reset_sense_interface input_reset_sense
#define snd_redetermine_modes_and_reload_se() { \
    snd_determine_modes(resident->bgm_mode, resident->se_mode); \
    snd_load(SE_FN, SND_LOAD_SE); \
}

#include "src/op/main/main.inl"
#pragma codeseg
