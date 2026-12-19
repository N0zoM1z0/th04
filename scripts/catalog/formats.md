# Archives, images, fonts, memory and score-file services

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [probes/capture_th04_dos_boss_suffix.py](../probes/capture_th04_dos_boss_suffix.py) | command | Capture the ordinary Boss suffix with explicit dialogue and Continue keyboard cues. |
| [probes/maine_score_function_harness.py](../probes/maine_score_function_harness.py) | support | Shared cold source/OMF/link gate for one MAINE SCORE_TEXT function. |
| [probes/op_score_function_harness.py](../probes/op_score_function_harness.py) | support | Cold source/OMF/link gate for one OP SCORE_TEXT decoded function. |
| [probes/probe_th04_bgimage_copy_intrinsic.py](../probes/probe_th04_bgimage_copy_intrinsic.py) | command | Test whether TC4J's __memcpy__ emits the target BGIMAGE REP MOVSD loops. |
| [probes/probe_th04_maine_regist_frontier_v483.py](../probes/probe_th04_maine_regist_frontier_v483.py) | command | Replay the v483 TH04 MAINE regist_menu() natural-C++ compiler frontier. |
| [probes/probe_th04_maine_regist_frontier_v831.py](../probes/probe_th04_maine_regist_frontier_v831.py) | command | Revalidate the MAINE regist_menu compiler frontier on the retained v489 baseline. |
| [probes/probe_th04_maine_regist_resources.py](../probes/probe_th04_maine_regist_resources.py) | command | Attest MAINE score-registration filenames and warning text in the target. |
| [probes/probe_th04_maine_score_cdg_data.py](../probes/probe_th04_maine_score_cdg_data.py) | command | Attest TH04 MAINE's score keyboard, filename, and CDG bit-mask data. |
| [probes/probe_th04_maine_score_full_cpp_v486.py](../probes/probe_th04_maine_score_full_cpp_v486.py) | command | Recover the complete TH04 MAINE SCORE_TEXT CODE body as one TC86 C++ TU. |
| [probes/probe_th04_maine_score_insert_cpp_v479.py](../probes/probe_th04_maine_score_insert_cpp_v479.py) | command | Recover TH04 MAINE SCORE_TEXT score insertion helper as natural TC86 C++. |
| [probes/probe_th04_maine_score_prefix_cpp_v480.py](../probes/probe_th04_maine_score_prefix_cpp_v480.py) | command | Recover first three TH04 MAINE SCORE_TEXT helpers as one natural TC86 owner. |
| [probes/probe_th04_maine_score_prefix_cpp_v481.py](../probes/probe_th04_maine_score_prefix_cpp_v481.py) | command | Extend TH04 MAINE SCORE_TEXT natural TC86 prefix through name cursor rendering. |
| [probes/probe_th04_maine_score_prefix_cpp_v482.py](../probes/probe_th04_maine_score_prefix_cpp_v482.py) | command | Extend TH04 MAINE SCORE_TEXT natural TC86 prefix through row/cursor helpers. |
| [probes/probe_th04_maine_score_producers_v468.py](../probes/probe_th04_maine_score_producers_v468.py) | command | Replay natural TH04 MAINE SND_LOAD_EXT and score/end TC86 producers. |
| [probes/probe_th04_maine_score_rect_cpp_v484.py](../probes/probe_th04_maine_score_rect_cpp_v484.py) | command | Recover TH04 MAINE SCORE_TEXT EGC rectangle copy as natural TC86 C++. |
| [probes/probe_th04_maine_score_super_cpp_v487.py](../probes/probe_th04_maine_score_super_cpp_v487.py) | command | Recover the historical TH04 MAINE SCORE_TEXT physical TC86 producer. |
| [probes/probe_th04_op_score_group_v488.py](../probes/probe_th04_op_score_group_v488.py) | command | Recover the historical TH04 OP score_db + score_e + hi_view TC86 producer. |
| [probes/probe_th04_pf_archive.py](../probes/probe_th04_pf_archive.py) | command | Validate TH04's pinned PAR archives and extract private decoder fixtures. |
| [probes/probe_th04_score_hiscore_boundaries.py](../probes/probe_th04_score_hiscore_boundaries.py) | command | Target-review selected TH04 OP/MAINE SCORE hiscore boundaries without accepting decompiled C++. |
| [probes/probe_th04_zun_memchk_dos_puts2.py](../probes/probe_th04_zun_memchk_dos_puts2.py) | command | Prove MEMCHK sub_38E is the maintained shared DOS_PUTS2 source instance. |
| [probes/replay_th04_bgimage_natural.py](../probes/replay_th04_bgimage_natural.py) | command | Replay maintained OP/MAINE BGIMAGE source as a bounded nonexact control. |
| [probes/replay_th04_maine_score_insert.py](../probes/replay_th04_maine_score_insert.py) | command | Cold-compile the maintained MAINE score-insertion body and relink SCORE_TEXT. |
| [probes/replay_th04_maine_score_tail.py](../probes/replay_th04_maine_score_tail.py) | command | Cold-replay maintained MAINE regist_menu and final SCORE EGC helpers. |
| [probes/replay_th04_maine_scoredat_decode.py](../probes/replay_th04_maine_scoredat_decode.py) | command | Cold-compile and raw-compare MAINE's natural score-data decoder. |
| [probes/replay_th04_maine_scoredat_encode.py](../probes/replay_th04_maine_scoredat_encode.py) | command | Cold-compile and raw-compare MAINE's target-derived natural score encoder. |
| [probes/replay_th04_zun_dos_axdx.py](../probes/replay_th04_zun_dos_axdx.py) | command | Cold-replace ZUN's DOS_AXDX library member after local DOS_FREE support. |
| [probes/replay_th04_zun_dos_free.py](../probes/replay_th04_zun_dos_free.py) | command | Cold-replace ZUN's DOS_FREE library member after local FILE_READ support. |
| [probes/replay_th04_zun_dos_puts2.py](../probes/replay_th04_zun_dos_puts2.py) | command | Cold-replace ZUN's DOS_PUTS2 library member after local DOS_AXDX support. |
| [probes/replay_th04_zun_file_append.py](../probes/replay_th04_zun_file_append.py) | command | Cold-replace ZUN's FILE_APPEND library member after local FILE_SEEK support. |
| [probes/replay_th04_zun_file_close.py](../probes/replay_th04_zun_file_close.py) | command | Cold-replace ZUN's FILE_FLUSH/FILE_CLOSE library member after local FILE_APPEND support. |
| [probes/replay_th04_zun_file_create.py](../probes/replay_th04_zun_file_create.py) | command | Cold-replace ZUN's FILE_CREATE library member after local DOS_PUTS2 support. |
| [probes/replay_th04_zun_file_read.py](../probes/replay_th04_zun_file_read.py) | command | Cold-replace ZUN's FILE_READ library member with checked-in TASM source. |
| [probes/replay_th04_zun_file_ropen.py](../probes/replay_th04_zun_file_ropen.py) | command | Cold-replace ZUN's FILE_ROPEN library member after local FILE_CREATE support. |
| [probes/replay_th04_zun_file_seek.py](../probes/replay_th04_zun_file_seek.py) | command | Cold-replace ZUN's FILE_SEEK/FILE_TELL library member after local FILE_WRITE support. |
| [probes/replay_th04_zun_file_state.py](../probes/replay_th04_zun_file_state.py) | command | Cold-replace ZUN's FIL data/BSS library member after local VERSION/GRP support. |
| [probes/replay_th04_zun_file_write.py](../probes/replay_th04_zun_file_write.py) | command | Cold-replace ZUN's FILE_WRITE library member after local FILE_ROPEN support. |
| [probes/replay_th04_zun_fontopen.py](../probes/replay_th04_zun_fontopen.py) | command | Cold-replace ZUN's FONTFILE_OPEN/DOS_ROPEN library member after local file helpers. |
| [probes/th04_sparse_font_gdb.py](../probes/th04_sparse_font_gdb.py) | support | Read sparse full fonts/video/RAM at original MAIN score-return boundaries. |
