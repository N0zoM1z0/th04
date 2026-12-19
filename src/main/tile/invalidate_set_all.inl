#pragma option -k-

inline void tiles_invalidate_set_all(uint32_t value)
{
	// ZUN bloat: memset(halftiles_dirty, value, sizeof(halftiles_dirty));
	// ZUN landmine: Should clear the direction flag to ensure that `REP STOSD`
	// actually overwrites [halftiles_dirty] instead of the 1,600 bytes before.
	_ES = FP_SEG(halftiles_dirty);
	_DI = FP_OFF(halftiles_dirty);
	_EAX = (value | (value << 8) | (value << 16) | (value << 24));
	_CX = (sizeof(halftiles_dirty) / sizeof(uint32_t));
	REP STOSD;
}
