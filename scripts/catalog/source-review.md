# Source ownership, dependencies and provenance review

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [audit_compat_dependencies.py](../audit_compat_dependencies.py) | command | Inventory and validate the temporary compat/rec98 migration boundary. |
| [compare_th04_original_code.py](../compare_th04_original_code.py) | command | Find each product function in the original executable and check its references; list what is not found. |
| [decoded_function_acceptance.py](../decoded_function_acceptance.py) | command | Validate and cold-replay artifact-local decoded TH04 function acceptance. |
| [mine_shared_blocks.py](../mine_shared_blocks.py) | command | Mine relocation-normalized cross-game byte blocks as routing candidates only. |
| [probes/audit_th04_native_maine_mz.py](../probes/audit_th04_native_maine_mz.py) | command | Audit a successful native TH04 MZ at two DOS load segments. |
| [probes/audit_th04_native_op_mz.py](../probes/audit_th04_native_op_mz.py) | command | Audit a successful standalone TH04 OP MZ and every relocation site. |
| [probes/audit_th04_op_menu_calls.py](../probes/audit_th04_op_menu_calls.py) | command | Compare bounded OP menu drawing calls with the attested decoded target. |
| [probes/check_th04_bullet_default_objects.py](../probes/check_th04_bullet_default_objects.py) | command | Cold-check complete default bullet renderer OMF against a source revision. |
| [probes/check_th04_bullet_invalidation.py](../probes/check_th04_bullet_invalidation.py) | command | Check the complete linked bullet invalidator's operand and call contract. |
| [probes/check_th04_carpet_animation_table.py](../probes/check_th04_carpet_animation_table.py) | command | Check all Stage 4 carpet lighting cells against the attested MAIN table. |
| [probes/check_th04_pointnum_renderer.py](../probes/check_th04_pointnum_renderer.py) | command | Check the complete linked point-number renderer's operand and call contract. |
| [probes/check_th04_renderer_default_objects.py](../probes/check_th04_renderer_default_objects.py) | command | Cold-check that native renderer segment branches leave default OMF unchanged. |
| [probes/compact_op_maine_snapshot.py](../probes/compact_op_maine_snapshot.py) | support | Materialize the OP/MAINE replay inputs without cloning all of ReC98. |
| [probes/inventory_th04_maine_support.py](../probes/inventory_th04_maine_support.py) | command | Map native MAINE unresolved names to a pinned historical archive inventory. |
| [probes/inventory_th04_native_main.py](../probes/inventory_th04_native_main.py) | command | Report missing quoted includes in maintained MAIN source and inlines. |
| [probes/probe_th04_carpet_natural_context.py](../probes/probe_th04_carpet_natural_context.py) | command | Cold-compile TH04 stages.cpp and inspect natural carpet register directions. |
| [probes/probe_th04_carpet_semantic_lineage.py](../probes/probe_th04_carpet_semantic_lineage.py) | command | Scan every registered TH01-TH05 target for a semantic carpet-column analogue. |
| [probes/probe_th04_checkerboard_semantic_lineage.py](../probes/probe_th04_checkerboard_semantic_lineage.py) | command | Scan registered TH01-TH05 target images for checkerboard-like LOOP cores. |
| [probes/probe_th04_demo_link_order.py](../probes/probe_th04_demo_link_order.py) | command | Relink the attested v214 MAIN snapshot with two DEMO object-order controls. |
| [probes/probe_th04_demo_midfunction_segment.py](../probes/probe_th04_demo_midfunction_segment.py) | command | Test TC4J code-segment controls inside the MAIN pause() function. |
| [probes/probe_th04_demo_pause_split.py](../probes/probe_th04_demo_pause_split.py) | command | Test a source-level pause split and byte-aligned DEMO code segments. |
| [probes/probe_th04_demo_tlink_switches.py](../probes/probe_th04_demo_tlink_switches.py) | command | Test whether active TLINK switches reorder MAIN stage-session relocations. |
| [probes/probe_th04_dialog_line_info.py](../probes/probe_th04_dialog_line_info.py) | command | Check whether TC4J -y changes DIALOG_TEXT FIXUPP batching without code drift. |
| [probes/probe_th04_dialog_segment_flush.py](../probes/probe_th04_dialog_segment_flush.py) | command | Test whether a source-level code-segment switch flushes TC4J OMF FIXUPP. |
| [probes/probe_th04_end_scroll_copy.py](../probes/probe_th04_end_scroll_copy.py) | command | Probe natural TC4J far-to-near copy code for END_TEXT scroll helper. |
| [probes/probe_th04_final_blocker_crossartifact.py](../probes/probe_th04_final_blocker_crossartifact.py) | command | Scan every registered TH01-TH05 target image for final TH04 blocker motifs. |
| [probes/probe_th04_final_blocker_upstream_provenance_v495.py](../probes/probe_th04_final_blocker_upstream_provenance_v495.py) | command | Audit pinned ReC98 history and the MAGNet2010 leak for final-blocker provenance. |
| [probes/probe_th04_gameplay_conditional.py](../probes/probe_th04_gameplay_conditional.py) | command | Probe TC4J zero-distance jumps for two MAIN gameplay conditionals. |
| [probes/probe_th04_gameplay_increment.py](../probes/probe_th04_gameplay_increment.py) | command | Test natural TC4J frame-increment spellings in the MAIN gameplay loop. |
| [probes/probe_th04_gameplay_ternary.py](../probes/probe_th04_gameplay_ternary.py) | command | Test a target-motivated conditional-expression producer in gameplay_loop. |
| [probes/probe_th04_historical_bdata_extent_v491.py](../probes/probe_th04_historical_bdata_extent_v491.py) | command | Test real historical MASTER b_data.OBJ as the TH04 T-extent mechanism. |
| [probes/probe_th04_laser_count.py](../probes/probe_th04_laser_count.py) | command | Test whether natural length expressions change TC4J's laser copy setup. |
| [probes/probe_th04_magnet_transcription_provenance_v496.py](../probes/probe_th04_magnet_transcription_provenance_v496.py) | command | Audit every pinned TH04 commit that changes [MAGNet2010] provenance tags. |
| [probes/probe_th04_maine_bb81_cpp_v475.py](../probes/probe_th04_maine_bb81_cpp_v475.py) | command | Recover TH04 MAINE sub_BB81() as natural TC86 C++. |
| [probes/probe_th04_maine_box_masks.py](../probes/probe_th04_maine_box_masks.py) | command | Attest MAINE's five semantic cutscene EGC masks in the decoded target. |
| [probes/probe_th04_maine_cutscene_data.py](../probes/probe_th04_maine_cutscene_data.py) | command | Check TH04 MAINE cutscene masks against the attested target and TC4J OMF. |
| [probes/probe_th04_maine_end_resources.py](../probes/probe_th04_maine_end_resources.py) | command | Attest MAINE staffroll and verdict filenames in the decoded TH04 target. |
| [probes/probe_th04_maine_fraction_cpp_v473.py](../probes/probe_th04_maine_fraction_cpp_v473.py) | command | Recover TH04 MAINE graph_fraction_of_million_put() as natural TC86 C++. |
| [probes/probe_th04_maine_graph3_cpp_v471.py](../probes/probe_th04_maine_graph3_cpp_v471.py) | command | Recover TH04 MAINE graph_3_digit_put() as natural TC86 C++. |
| [probes/probe_th04_maine_segment_topology_v470.py](../probes/probe_th04_maine_segment_topology_v470.py) | command | Recover the TH04 MAINE monolith as natural segment-level physical owners. |
| [probes/probe_th04_maine_skill_cpp_v472.py](../probes/probe_th04_maine_skill_cpp_v472.py) | command | Recover TH04 MAINE skill_apply_and_graph_percentage_put() as TC86 C++. |
| [probes/probe_th04_maine_snd_se_boundaries.py](../probes/probe_th04_maine_snd_se_boundaries.py) | command | Target-first physical boundary review for MAINE SND_SE_PLAY / snd_se_update. |
| [probes/probe_th04_maine_sound_state.py](../probes/probe_th04_maine_sound_state.py) | command | Attest the TH04 MAINE SE tables and initial sound state in the decoded target. |
| [probes/probe_th04_maine_staff_dissolve_cpp_v477.py](../probes/probe_th04_maine_staff_dissolve_cpp_v477.py) | command | Recover the first four TH04 MAINE staff-roll helpers as one TC86 C++ TU. |
| [probes/probe_th04_maine_staff_full_cpp_v478.py](../probes/probe_th04_maine_staff_full_cpp_v478.py) | command | Recover the complete TH04 MAINE staff-roll MAINE_01 owner as TC86 C++. |
| [probes/probe_th04_maine_verdict_animate_cpp_v476.py](../probes/probe_th04_maine_verdict_animate_cpp_v476.py) | command | Fuse TH04 MAINE sub_BB81() + verdict_animate() into one natural TC86 TU. |
| [probes/probe_th04_maine_verdict_cpp_v474.py](../probes/probe_th04_maine_verdict_cpp_v474.py) | command | Recover the first TH04 MAINE verdict owner as one natural TC86 C++ TU. |
| [probes/probe_th04_maine_verdict_resource_omf.py](../probes/probe_th04_maine_verdict_resource_omf.py) | command | Compare compiled verdict resource LEDATA with named decoded MAINE data. |
| [probes/probe_th04_maine_verdict_resources.py](../probes/probe_th04_maine_verdict_resources.py) | command | Attest the bounded MAINE verdict display data block in the decoded target. |
| [probes/probe_th04_master_object_split.py](../probes/probe_th04_master_object_split.py) | command | Replay the OP/MAINE master.lib OMF-boundary hypothesis on a frozen v214 overlay. |
| [probes/probe_th04_master_vs_object.py](../probes/probe_th04_master_vs_object.py) | command | Replay the TH04 MASTER.LIB VS.OBJ data-owner hypothesis on v400 topology. |
| [probes/probe_th04_memchk_boundaries.py](../probes/probe_th04_memchk_boundaries.py) | command | Review TH04 MEMCHK authored-function boundaries on target bytes. |
| [probes/probe_th04_mz_minalloc_stack_v490.py](../probes/probe_th04_mz_minalloc_stack_v490.py) | command | Show that TH04 DOS-MZ minalloc is derived from file extent and initial stack end. |
| [probes/probe_th04_native_empty_ring.py](../probes/probe_th04_native_empty_ring.py) | command | Execute native MAIN ring tuning and clipping in an isolated x86 Oracle. |
| [probes/probe_th04_native_input_timing.py](../probes/probe_th04_native_input_timing.py) | command | Exercise compiled input latches and release/press waits with synthetic I/O. |
| [probes/probe_th04_native_zun_composite.py](../probes/probe_th04_native_zun_composite.py) | command | Build TH04 ZUN's flat COM payload from maintained source components. |
| [probes/probe_th04_native_zun_resident.py](../probes/probe_th04_native_zun_resident.py) | command | Cold-link TH04's source-only Tiny-model ZUN resident COM component. |
| [probes/probe_th04_op_assembly_backend_frontier.py](../probes/probe_th04_op_assembly_backend_frontier.py) | command | Bound TC4J's -B/TASM32 producer path on the remaining natural OP blockers. |
| [probes/probe_th04_op_hi_view_boundaries.py](../probes/probe_th04_op_hi_view_boundaries.py) | command | Review five OP hi_view physical functions, including Ghidra's truncated rank_render. |
| [probes/probe_th04_op_music_segment_order.py](../probes/probe_th04_op_music_segment_order.py) | command | Replay TH04 OP's OP_MUSIC_TEXT as a separate OMF contribution. |
| [probes/probe_th04_op_snd_load_provenance_v823.py](../probes/probe_th04_op_snd_load_provenance_v823.py) | command | Bound TH04 OP SND_LOAD to one two-byte source-provenance question. |
| [probes/probe_th04_op_snd_se_shared.py](../probes/probe_th04_op_snd_se_shared.py) | command | Bound the TH04 OP sound blockers with same-game producer evidence. |
| [probes/probe_th04_op_sound_state.py](../probes/probe_th04_op_sound_state.py) | command | Attest OP's shared TH04 sound tables and initial SE state. |
| [probes/probe_th04_op_title_trace.py](../probes/probe_th04_op_title_trace.py) | command | Cold-build an OP title trace overlay and restore every product input. |
| [probes/probe_th04_opmusic_nopoly_hybrid.py](../probes/probe_th04_opmusic_nopoly_hybrid.py) | command | Replay the cross-game-corroborated TH04 OP nopoly_B_put copy core. |
| [probes/probe_th04_slowdown_reset.py](../probes/probe_th04_slowdown_reset.py) | command | Execute the attested MAIN delay owner with synthetic VSync counts, no PC-98 timing claim. |
| [probes/probe_th04_snd_load_th03.py](../probes/probe_th04_snd_load_th03.py) | command | Cross-check TH03's homologous snd_load against the TH04 89 C3 blocker. |
| [probes/probe_th04_tasm_even_context.py](../probes/probe_th04_tasm_even_context.py) | command | Replay TASM 5.0 EVEN fill control from checked-in symbolic source. |
| [probes/probe_th04_tlink_switch_surface_v441.py](../probes/probe_th04_tlink_switch_surface_v441.py) | command | Bound the remaining active-TLINK switch surface on current OP/MAINE candidates. |
| [probes/probe_th04_tlink_uninitialized_segments.py](../probes/probe_th04_tlink_uninitialized_segments.py) | command | Replay TLINK /i against the current TH04 OP/MAINE packed frontier. |
| [probes/probe_th04_trial_intake_v500.py](../probes/probe_th04_trial_intake_v500.py) | command | Fail-closed intake for a candidate TH04 1998-07-02 trial self-extractor. |
| [probes/probe_th04_trial_upstream_history_v504.py](../probes/probe_th04_trial_upstream_history_v504.py) | command | Audit pinned ReC98 mainline history for TH04 trial/prototype provenance. |
| [probes/probe_th04_zun_cfg_current_link.py](../probes/probe_th04_zun_cfg_current_link.py) | command | Revalidate TH04 ZUN cfg_init against the current reduced-runtime resident link. |
| [probes/probe_th04_zun_cfg_function_local.py](../probes/probe_th04_zun_cfg_function_local.py) | command | Validate maintained ZUN cfg_init codegen independently of resident link layout. |
| [probes/probe_th04_zun_generated_asm_provenance.py](../probes/probe_th04_zun_generated_asm_provenance.py) | command | Pin negative source provenance for TH04 ZUNINIT/MEMCHK candidate assembly. |
| [probes/probe_th04_zun_main_barrier_provenance.py](../probes/probe_th04_zun_main_barrier_provenance.py) | command | Audit pinned ReC98 history for the ZUN resident self-assignment barriers. |
| [probes/probe_th04_zun_main_branch_shapes.py](../probes/probe_th04_zun_main_branch_shapes.py) | command | Test semantic C++ branch shapes against the pinned ZUN _main CODE extent. |
| [probes/probe_th04_zun_main_inline_error_helper.py](../probes/probe_th04_zun_main_inline_error_helper.py) | command | Test genuine error-print helper inlining in the ZUN resident main. |
| [probes/probe_th04_zun_main_local_barrier_surface.py](../probes/probe_th04_zun_main_local_barrier_surface.py) | command | Close bounded natural-local and non-optimizer profile routes for ZUN _main. |
| [probes/probe_th04_zun_main_optimizer_profile.py](../probes/probe_th04_zun_main_optimizer_profile.py) | command | Bound the supported TC4J optimizer/debug profile surface for TH04 ZUN _main. |
| [probes/probe_th04_zun_main_pragma_optimizer_scope.py](../probes/probe_th04_zun_main_pragma_optimizer_scope.py) | command | Close the #pragma option -O- scope route for TH04 ZUN resident _main. |
| [probes/probe_th04_zun_main_pragma_speed_scope.py](../probes/probe_th04_zun_main_pragma_speed_scope.py) | command | Probe function and inner-statement #pragma option -G scope in ZUN _main. |
| [probes/probe_th04_zun_main_structural_if.py](../probes/probe_th04_zun_main_structural_if.py) | command | Test semantically equivalent if/else organizations for TH04 ZUN _main. |
| [probes/probe_th04_zun_master_patch_v493.py](../probes/probe_th04_zun_master_patch_v493.py) | command | Prove that TH04/TH05 use ZUN-modified MASTER code, not masters.lib verbatim. |
| [probes/probe_th04_zun_ongchk_boundaries.py](../probes/probe_th04_zun_ongchk_boundaries.py) | command | Review ONGCHK call entries and two Ghidra-split shared tails from target bytes. |
| [probes/probe_th04_zun_resident_shift.py](../probes/probe_th04_zun_resident_shift.py) | command | Diagnose ZUN resident layout displacement without mutating either binary. |
| [probes/probe_th04_zuninit_boundaries.py](../probes/probe_th04_zuninit_boundaries.py) | command | Review the complete TH04 ZUNINIT physical function/data partition. |
| [probes/probe_th04_zuninit_crossgame_lineage.py](../probes/probe_th04_zuninit_crossgame_lineage.py) | command | Pin cross-game release-target lineage for shared TH02/TH04/TH05 ZUNINIT helpers. |
| [probes/probe_th04_zuninit_sjis_to_jis.py](../probes/probe_th04_zuninit_sjis_to_jis.py) | command | Check ZUNINIT's 18-byte character converter against independent codecs. |
| [probes/probe_th04_zuninit_text_support_asm.py](../probes/probe_th04_zuninit_text_support_asm.py) | command | Cold-assemble symbolic ZUNINIT SJIS/VRAM text support against release targets. |
| [probes/probe_th04_zuninit_text_vram.py](../probes/probe_th04_zuninit_text_vram.py) | command | Replay ZUNINIT's target text writer on its seven embedded messages. |
| [probes/probe_th04_zunsoft_animate_cpp_v466.py](../probes/probe_th04_zunsoft_animate_cpp_v466.py) | command | Replay the complete TH04 OP ZUNSOFT owner as natural TC86 C++. |
| [probes/probe_th04_zunsoft_palette_cpp_v465.py](../probes/probe_th04_zunsoft_palette_cpp_v465.py) | command | Recover TH04 OP zunsoft_palette_update_and_show() as natural TC86 C++. |
| [probes/probe_th04_zunsoft_pyro_cpp_v463.py](../probes/probe_th04_zunsoft_pyro_cpp_v463.py) | command | Recover TH04 OP zunsoft_pyro_new() as natural TC86 C++ and relink it exact. |
| [probes/probe_th04_zunsoft_update_cpp_v464.py](../probes/probe_th04_zunsoft_update_cpp_v464.py) | command | Recover TH04 OP zunsoft_update_and_render() as natural TC86 C++ and relink it exact. |
| [probes/replay_th04_enemy_helpers_natural.py](../probes/replay_th04_enemy_helpers_natural.py) | command | Compile the three MAIN enemy-script helpers without exact promotion. |
| [probes/replay_th04_enemy_script_natural.py](../probes/replay_th04_enemy_script_natural.py) | command | Compile the MAIN enemy VM and compare its complete switch topology. |
| [probes/replay_th04_item_splashes_init_natural.py](../probes/replay_th04_item_splashes_init_natural.py) | command | Compile the maintained natural item_splashes_init() source. |
| [probes/replay_th04_maine_alphabet_cursor.py](../probes/replay_th04_maine_alphabet_cursor.py) | command | Accept the bounded natural MAINE SCORE_TEXT alphabet cursor renderer. |
| [probes/replay_th04_maine_box_animate.py](../probes/replay_th04_maine_box_animate.py) | command | Cold-compile one maintained MAINE cutscene helper and relink CUTSCENE_TEXT. |
| [probes/replay_th04_maine_box_bg_free.py](../probes/replay_th04_maine_box_bg_free.py) | command | Cold-compile maintained TH04 box_bg_free and relink MAINE CUTSCENE_TEXT. |
| [probes/replay_th04_maine_box_bg_put.py](../probes/replay_th04_maine_box_bg_put.py) | command | Cold-compile maintained MAINE box_bg_put and relink CUTSCENE_TEXT. |
| [probes/replay_th04_maine_box_bg_snap.py](../probes/replay_th04_maine_box_bg_snap.py) | command | Cold-replay maintained natural C++ for MAINE box_bg_allocate_and_snap. |
| [probes/replay_th04_maine_cfg_resident_ptr.py](../probes/replay_th04_maine_cfg_resident_ptr.py) | command | Cold-compile maintained MAINE cfg_load_resident_ptr and relink MAINE_E_TEXT. |
| [probes/replay_th04_maine_cursor_advance.py](../probes/replay_th04_maine_cursor_advance.py) | command | Cold-compile maintained MAINE cursor_advance_and_animate and relink CUTSCENE_TEXT. |
| [probes/replay_th04_maine_cutscene_animate.py](../probes/replay_th04_maine_cutscene_animate.py) | command | Cold-replay maintained natural C++ for MAINE cutscene_animate. |
| [probes/replay_th04_maine_cutscene_script_free.py](../probes/replay_th04_maine_cutscene_script_free.py) | command | Cold-compile the maintained TH04 cutscene-script no-op and relink MAINE. |
| [probes/replay_th04_maine_end_animate.py](../probes/replay_th04_maine_end_animate.py) | command | Cold-compile maintained MAINE end_animate and relink MAINE_E_TEXT. |
| [probes/replay_th04_maine_game_exit_and_exec.py](../probes/replay_th04_maine_game_exit_and_exec.py) | command | Cold-compile maintained MAINE game_exit_and_exec and relink MAINE_E_TEXT. |
| [probes/replay_th04_maine_game_init_main.py](../probes/replay_th04_maine_game_init_main.py) | command | Cold-compile maintained MAINE game_init_main and verify TLINK same-segment call optimization. |
| [probes/replay_th04_maine_main.py](../probes/replay_th04_maine_main.py) | command | Cold-replay maintained natural C++ for MAINE's 400-byte _main. |
| [probes/replay_th04_maine_name_cursor.py](../probes/replay_th04_maine_name_cursor.py) | command | Accept the bounded natural MAINE SCORE_TEXT name cursor renderer. |
| [probes/replay_th04_maine_pic_copy_to_other.py](../probes/replay_th04_maine_pic_copy_to_other.py) | command | Cold-compile maintained MAINE pic_copy_to_other and relink CUTSCENE_TEXT. |
| [probes/replay_th04_maine_pic_put_both_masked.py](../probes/replay_th04_maine_pic_put_both_masked.py) | command | Cold-replay maintained natural C++ for MAINE pic_put_both_masked. |
| [probes/replay_th04_maine_place_row.py](../probes/replay_th04_maine_place_row.py) | command | Accept the bounded natural MAINE SCORE_TEXT score-entry row renderer. |
| [probes/replay_th04_maine_places.py](../probes/replay_th04_maine_places.py) | command | Accept the bounded natural MAINE SCORE_TEXT row dispatcher. |
| [probes/replay_th04_maine_script_load.py](../probes/replay_th04_maine_script_load.py) | command | Cold-compile maintained TH04 cutscene_script_load and relink MAINE. |
| [probes/replay_th04_maine_script_op.py](../probes/replay_th04_maine_script_op.py) | command | Cold-replay maintained natural C++ for MAINE's large script dispatcher. |
| [probes/replay_th04_maine_script_param_first.py](../probes/replay_th04_maine_script_param_first.py) | command | Cold-compile maintained TH04 script_param_read_number_first and relink MAINE. |
| [probes/replay_th04_maine_script_param_second.py](../probes/replay_th04_maine_script_param_second.py) | command | Cold-compile maintained TH04 script_param_read_number_second and relink MAINE. |
| [probes/replay_th04_maine_skill_percentage.py](../probes/replay_th04_maine_skill_percentage.py) | command | Cold-replay maintained natural C++ for MAINE skill_apply_and_graph_percentage_put. |
| [probes/replay_th04_maine_snd_load_hybrid_v829.py](../probes/replay_th04_maine_snd_load_hybrid_v829.py) | command | Replay TH04 MAINE SND_LOAD from the maintained v828 hybrid source. |
| [probes/replay_th04_maine_snd_se_crossgame_v830.py](../probes/replay_th04_maine_snd_se_crossgame_v830.py) | command | Replay TH04 MAINE shared sound functions from maintained cross-game hybrid source. |
| [probes/replay_th04_maine_staff_dissolves.py](../probes/replay_th04_maine_staff_dissolves.py) | command | Cold-replay six maintained natural-C++ MAINE staff dissolve helpers. |
| [probes/replay_th04_maine_staffroll_animate.py](../probes/replay_th04_maine_staffroll_animate.py) | command | Cold-replay maintained natural C++ for MAINE staffroll_animate. |
| [probes/replay_th04_maine_stage_put.py](../probes/replay_th04_maine_stage_put.py) | command | Accept the bounded natural MAINE SCORE_TEXT stage renderer. |
| [probes/replay_th04_maine_sub_b81d.py](../probes/replay_th04_maine_sub_b81d.py) | command | Cold-replay maintained natural C++ for MAINE sub_B81D. |
| [probes/replay_th04_maine_sub_b9f2.py](../probes/replay_th04_maine_sub_b9f2.py) | command | Cold-replay maintained natural C++ for MAINE sub_B9F2 and its switch table. |
| [probes/replay_th04_maine_verdict_owner.py](../probes/replay_th04_maine_verdict_owner.py) | command | Cold-replay maintained natural C++ for MAINE sub_BB81 + verdict_animate. |
| [probes/replay_th04_op_big_menu_title.py](../probes/replay_th04_op_big_menu_title.py) | command | Cold-replay maintained natural C++ for OP op_animate and playchar_menu. |
| [probes/replay_th04_op_cfg_load.py](../probes/replay_th04_op_cfg_load.py) | command | Cold-compile maintained OP cfg_load and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_cfg_save.py](../probes/replay_th04_op_cfg_save.py) | command | Cold-compile maintained OP cfg_save and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_cfg_save_exit.py](../probes/replay_th04_op_cfg_save_exit.py) | command | Cold-compile maintained OP cfg_save_exit and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_clear_sprites.py](../probes/replay_th04_op_clear_sprites.py) | command | Probe OP's bounded natural registration-view clear/sprite initializer. |
| [probes/replay_th04_op_cmt_fadein_both_animate.py](../probes/replay_th04_op_cmt_fadein_both_animate.py) | command | Cold-compile maintained OP cmt_fadein_both_animate and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_cmt_load.py](../probes/replay_th04_op_cmt_load.py) | command | Cold-compile maintained OP cmt_load and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_cmt_load_unput_and_put_both_animate.py](../probes/replay_th04_op_cmt_load_unput_and_put_both_animate.py) | command | Cold-compile maintained OP cmt_load_unput_and_put_both_animate and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_cmt_put.py](../probes/replay_th04_op_cmt_put.py) | command | Cold-compile maintained OP cmt_put and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_cmt_unput_both_animate.py](../probes/replay_th04_op_cmt_unput_both_animate.py) | command | Cold-compile maintained OP cmt_unput_both_animate and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_dropdown.py](../probes/replay_th04_op_dropdown.py) | command | Cold-compile maintained OP dropdown animation and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_frame_delay_2.py](../probes/replay_th04_op_frame_delay_2.py) | command | Cold-relink OP with the maintained second frame-delay producer. |
| [probes/replay_th04_op_game_exit_to_dos.py](../probes/replay_th04_op_game_exit_to_dos.py) | command | Cold-compile maintained OP game_exit_to_dos and verify TLINK call optimization. |
| [probes/replay_th04_op_game_init_op.py](../probes/replay_th04_op_game_init_op.py) | command | Cold-compile maintained OP game_init_op and verify TLINK same-segment call optimization. |
| [probes/replay_th04_op_help_put.py](../probes/replay_th04_op_help_put.py) | command | Cold-compile maintained OP BGM/SE help renderers and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_main_cdg_free.py](../probes/replay_th04_op_main_cdg_free.py) | command | Cold-compile maintained OP main_cdg_free and relink OP_TITLE_TEXT. |
| [probes/replay_th04_op_main_cdg_load.py](../probes/replay_th04_op_main_cdg_load.py) | command | Cold-compile maintained OP main_cdg_load and relink OP_TITLE_TEXT. |
| [probes/replay_th04_op_main_remaining.py](../probes/replay_th04_op_main_remaining.py) | command | Cold-replay six maintained natural-C++ OP_MAIN_TEXT bodies with TC86 -S boundary evidence. |
| [probes/replay_th04_op_maine_cdg_load.py](../probes/replay_th04_op_maine_cdg_load.py) | command | Compatibility entry point for historical CDG module replay commands. |
| [probes/replay_th04_op_maine_game_exit.py](../probes/replay_th04_op_maine_game_exit.py) | command | Cold-compile maintained shared game_exit and relink OP or MAINE. |
| [probes/replay_th04_op_maine_shared_asm.py](../probes/replay_th04_op_maine_shared_asm.py) | command | Cold-replay a maintained ASM module in its OP/MAINE artifact owners. |
| [probes/replay_th04_op_mchar_remaining.py](../probes/replay_th04_op_mchar_remaining.py) | command | Cold-replay five maintained natural-C++ OP m_char.cpp function bodies. |
| [probes/replay_th04_op_menu_sel_update.py](../probes/replay_th04_op_menu_sel_update.py) | command | Cold-compile maintained OP menu_sel_update_and_render and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_music_remaining.py](../probes/replay_th04_op_music_remaining.py) | command | Cold-replay natural-C++ OP polygons_update_and_render + musicroom_menu. |
| [probes/replay_th04_op_music_update_render_and_flip.py](../probes/replay_th04_op_music_update_render_and_flip.py) | command | Cold-compile maintained OP music_update_render_and_flip and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_nopoly_b_put_hybrid_v826.py](../probes/replay_th04_op_nopoly_b_put_hybrid_v826.py) | command | Replay TH04 OP nopoly_B_put() from a narrowed cross-game hybrid source. |
| [probes/replay_th04_op_nopoly_free.py](../probes/replay_th04_op_nopoly_free.py) | command | Cold-compile maintained OP nopoly_B_free and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_nopoly_snap.py](../probes/replay_th04_op_nopoly_snap.py) | command | Cold-compile maintained OP nopoly_B_snap and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_pic_darken.py](../probes/replay_th04_op_pic_darken.py) | command | Cold-compile maintained OP pic_darken and relink OP_01_TEXT. |
| [probes/replay_th04_op_place_put.py](../probes/replay_th04_op_place_put.py) | command | Accept the bounded natural OP SCORE_TEXT two-column row renderer. |
| [probes/replay_th04_op_playchar_menu_initial.py](../probes/replay_th04_op_playchar_menu_initial.py) | command | Cold-compile maintained OP playchar_menu_put_initial and relink OP_01_TEXT. |
| [probes/replay_th04_op_playchar_title_box_put.py](../probes/replay_th04_op_playchar_title_box_put.py) | command | Cold-compile maintained OP playchar_title_box_put and relink OP_01_TEXT. |
| [probes/replay_th04_op_playchar_titles_put.py](../probes/replay_th04_op_playchar_titles_put.py) | command | Cold-compile maintained OP playchar_titles_put and relink OP_01_TEXT. |
| [probes/replay_th04_op_polygon_build.py](../probes/replay_th04_op_polygon_build.py) | command | Cold-compile maintained OP polygon_build and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_raise_bg_free.py](../probes/replay_th04_op_raise_bg_free.py) | command | Cold-compile maintained OP raise_bg_free and relink OP_01_TEXT. |
| [probes/replay_th04_op_rank_render.py](../probes/replay_th04_op_rank_render.py) | command | Accept the bounded natural OP SCORE_TEXT rank renderer with its reachable tail. |
| [probes/replay_th04_op_rollup.py](../probes/replay_th04_op_rollup.py) | command | Cold-compile maintained OP rollup and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_se_choice_put.py](../probes/replay_th04_op_se_choice_put.py) | command | Cold-compile maintained OP se_choice_put and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_setup_menu.py](../probes/replay_th04_op_setup_menu.py) | command | Cold-compile maintained OP setup_menu and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_setup_submenus.py](../probes/replay_th04_op_setup_submenus.py) | command | Cold-replay maintained natural C++ for OP setup_bgm_menu + setup_se_menu. |
| [probes/replay_th04_op_shottype_menu_initial.py](../probes/replay_th04_op_shottype_menu_initial.py) | command | Cold-compile maintained OP shottype_menu_put_initial and relink OP_01_TEXT. |
| [probes/replay_th04_op_singleline.py](../probes/replay_th04_op_singleline.py) | command | Cold-compile maintained OP singleline and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_snd_load_hybrid_v828.py](../probes/replay_th04_op_snd_load_hybrid_v828.py) | command | Replay TH04 OP SND_LOAD from complete maintained hybrid source. |
| [probes/replay_th04_op_snd_se_crossgame_v827.py](../probes/replay_th04_op_snd_se_crossgame_v827.py) | command | Replay TH04 OP shared sound functions with TH05 release-target provenance. |
| [probes/replay_th04_op_stage_put.py](../probes/replay_th04_op_stage_put.py) | command | Cold-compile OP's maintained high-score stage renderer and relink SCORE_TEXT. |
| [probes/replay_th04_op_start_extra.py](../probes/replay_th04_op_start_extra.py) | command | Cold-compile maintained OP start_extra and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_start_game.py](../probes/replay_th04_op_start_game.py) | command | Cold-compile maintained OP start_game and relink OP_MAIN_TEXT. |
| [probes/replay_th04_op_track_put_both.py](../probes/replay_th04_op_track_put_both.py) | command | Cold-compile maintained OP track_put_both and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_tracklist_put_both.py](../probes/replay_th04_op_tracklist_put_both.py) | command | Cold-compile maintained OP tracklist_put_both and relink OP_MUSIC_TEXT. |
| [probes/replay_th04_op_window_dropdown_put.py](../probes/replay_th04_op_window_dropdown_put.py) | command | Cold-compile maintained OP window_dropdown_put and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_window_rollup_put.py](../probes/replay_th04_op_window_rollup_put.py) | command | Cold-compile maintained OP window_rollup_put and relink OP_SETUP_TEXT. |
| [probes/replay_th04_op_zunsoft_natural.py](../probes/replay_th04_op_zunsoft_natural.py) | command | Cold-replay the four maintained natural-C++ TH04 OP ZUNSOFT functions. |
| [probes/replay_th04_scroll_driver_natural.py](../probes/replay_th04_scroll_driver_natural.py) | command | Compile the maintained MAI_TEXT scroll driver without ReC98 source. |
| [probes/replay_th04_scroll_tile_ring_natural.py](../probes/replay_th04_scroll_tile_ring_natural.py) | command | Compile the maintained END_TEXT tile-ring helper from checked-in source. |
| [probes/replay_th04_shared_delay_measure.py](../probes/replay_th04_shared_delay_measure.py) | command | Cold-relink OP and MAINE with the maintained shared delay-until-measure TU. |
| [probes/replay_th04_shared_frame_delay.py](../probes/replay_th04_shared_frame_delay.py) | command | Cold-relink OP and MAINE with the maintained shared frame-delay TU. |
| [probes/replay_th04_shared_input_wait.py](../probes/replay_th04_shared_input_wait.py) | command | Cold-relink the maintained shared input-wait TU into OP and MAINE. |
| [probes/replay_th04_shared_mode.py](../probes/replay_th04_shared_mode.py) | command | Cold-relink OP and MAINE with the maintained shared sound-mode detection TU. |
| [probes/replay_th04_shared_se_reset.py](../probes/replay_th04_shared_se_reset.py) | command | Cold-relink the maintained shared sound-effect reset producer into OP/MAINE. |
| [probes/replay_th04_shared_vram.py](../probes/replay_th04_shared_vram.py) | command | Cold-relink OP and MAINE with the maintained shared VRAM-plane TU. |
| [probes/replay_th04_zun_cfg_init.py](../probes/replay_th04_zun_cfg_init.py) | command | Diagnostic A/B ZUN.COM replay with maintained cfg_init source. |
| [probes/replay_th04_zun_compact_master.py](../probes/replay_th04_zun_compact_master.py) | command | Cold-link the TH04 ZUN resident without the external 640-member masters.lib. |
| [probes/replay_th04_zun_launcher_tails.py](../probes/replay_th04_zun_launcher_tails.py) | command | Cold-link the two short ZUN launcher tail stubs from maintained ASM. |
| [probes/replay_th04_zun_main.py](../probes/replay_th04_zun_main.py) | command | Diagnose maintained ZUN resident main source in two isolated TC4J builds. |
| [probes/replay_th04_zun_memchk_natural.py](../probes/replay_th04_zun_memchk_natural.py) | command | Cold-build TH04 MEMCHK from natural C++ main plus shared DOS support. |
| [probes/replay_th04_zun_mixed_composite.py](../probes/replay_th04_zun_mixed_composite.py) | command | Check the local flat ZUN builder with mixed maintained and external inputs. |
| [probes/replay_th04_zun_ongchk.py](../probes/replay_th04_zun_ongchk.py) | command | Cold-link the maintained ONGCHK library component against TH04 ZUN. |
| [probes/replay_th04_zun_resdata.py](../probes/replay_th04_zun_resdata.py) | command | Cold-replace ZUN's resident-data library member with checked-in TASM source. |
| [probes/replay_th04_zun_resident_bmode.py](../probes/replay_th04_zun_resident_bmode.py) | command | Cold-replay the TH04 ZUN resident through TC4J's assembly backend. |
| [probes/replay_th04_zun_selector.py](../probes/replay_th04_zun_selector.py) | command | Cold-link the maintained 223-byte ZUN launcher selector stub. |
| [probes/replay_th04_zun_separate_link.py](../probes/replay_th04_zun_separate_link.py) | command | Cold-link the two checked-in ZUN C++ units with pinned external support. |
| [probes/replay_th04_zun_source_composite.py](../probes/replay_th04_zun_source_composite.py) | command | Cold-build maintained ZUN COM parts and verify their mixed flat composite. |
| [probes/replay_th04_zun_source_only.py](../probes/replay_th04_zun_source_only.py) | command | Compile maintained ZUN C++ units using only checked-in TH04 source/header text. |
| [probes/replay_th04_zun_version_grp.py](../probes/replay_th04_zun_version_grp.py) | command | Cold-replace ZUN's VERSION and GRP pure-data library members after local FONTOPEN support. |
| [probes/replay_th04_zuninit_symbolic.py](../probes/replay_th04_zuninit_symbolic.py) | command | Cold-link the complete ZUNINIT COM component from maintained symbolic ASM. |
| [probes/review_th04_enemy_es_preservation.py](../probes/review_th04_enemy_es_preservation.py) | command | Attest TH04 enemy ES-save sites and independent TH05 analogues. |
| [probes/th04_boss_suffix_keyboard.gdb](../probes/th04_boss_suffix_keyboard.gdb) | fixture | th04 boss suffix keyboard (filename-derived; inspect source before use). |
| [probes/th04_main_fault_trace.py](../probes/th04_main_fault_trace.py) | support | Private MAIN gameplay-call and decimal DIV checkpoints to Bochs port E9. |
| [probes/th04_sparse_actor_gdb.py](../probes/th04_sparse_actor_gdb.py) | support | Optional complete DGROUP stream at the original ordinary frame-write seam. |
| [probes/th04_sparse_input_gdb.py](../probes/th04_sparse_input_gdb.py) | support | Replay declared ordinary device edges one observed loop ahead. |
| [probes/th04_sparse_interrupt_gdb.py](../probes/th04_sparse_interrupt_gdb.py) | support | Read a stopped emulator's guest CPU/RAM on the collector deadline interrupt. |
| [probes/th04_stage_input_plan.py](../probes/th04_stage_input_plan.py) | support | Parse physical device intent separately from the expected DOS input latch. |
| [review_th04_main_functions.py](../review_th04_main_functions.py) | command | Conservatively review TH04 MAIN authored functions against exact byte owners. |
| [survey_rec98_outputs.py](../survey_rec98_outputs.py) | command | Survey every locally built ReC98 PC-98 output under strict local policy. |
