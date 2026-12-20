# Standalone DOS products and Windows packaging

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [audit_th04_dos_pi.py](../audit_th04_dos_pi.py) | command | Relink MAIN, OP and MAINE in shifted, interleaved and reversed layouts and check every reference against its OMF fixup. |
| [audit_th04_pi_registers.py](../audit_th04_pi_registers.py) | command | Screen immediate values that reach an address use through registers in the DOS products. |
| [build.py](../build.py) | command | Build/publish local-source DOS products after all requested build and link audits. |
| [build_th04_zun_pi.py](../build_th04_zun_pi.py) | command | Build ZUN.COM with every embedded program moved, for the position-independence route. |
| [build_zun_composite.py](../build_zun_composite.py) | command | Build the local-source ZUN container and embedded resident components. |
| [export_windows_play.py](../export_windows_play.py) | command | Package verified DOS products and launchers while retaining nonproduct image files. |
| [play_invincible.py](../play_invincible.py) | command | Launch (or `--stop`) the private invincible image in a persistent DOSBox-X window; `build.py --invincible-main` builds it. |
| [probes/probe_th04_native_main_backdrop_header.py](../probes/probe_th04_native_main_backdrop_header.py) | command | Compare the product-owned TH04 MAIN boss-backdrop API with pinned headers. |
| [probes/probe_th04_native_main_bb_header.py](../probes/probe_th04_native_main_bb_header.py) | command | Compare the product-owned TH04 MAIN BB tile API with pinned headers. |
| [probes/probe_th04_native_main_bg_header.py](../probes/probe_th04_native_main_bg_header.py) | command | Compare the product-owned TH04 MAIN background API with pinned headers. |
| [probes/probe_th04_native_main_bosses_header.py](../probes/probe_th04_native_main_bosses_header.py) | command | Compare the product-owned TH04 MAIN boss declarations with pinned headers. |
| [probes/probe_th04_native_main_bullet.py](../probes/probe_th04_native_main_bullet.py) | command | Compare the product-owned TH04 MAIN bullet API with pinned headers. |
| [probes/probe_th04_native_main_checkerb_header.py](../probes/probe_th04_native_main_checkerb_header.py) | command | Compare the product-owned TH04 MAIN checkerboard API with ReC98. |
| [probes/probe_th04_native_main_circle.py](../probes/probe_th04_native_main_circle.py) | command | Compare the product-owned TH04 MAIN circle API with the pinned header. |
| [probes/probe_th04_native_main_combat_headers.py](../probes/probe_th04_native_main_combat_headers.py) | command | Compare the product-owned TH04 MAIN combat/HUD/CDG headers. |
| [probes/probe_th04_native_main_common.py](../probes/probe_th04_native_main_common.py) | command | Compare the product-owned TH04 MAIN common macros with the pinned header. |
| [probes/probe_th04_native_main_compile_frontier.py](../probes/probe_th04_native_main_compile_frontier.py) | command | Compile mapped TH04 MAIN owners in a pinned scaffold tree. |
| [probes/probe_th04_native_main_custom.py](../probes/probe_th04_native_main_custom.py) | command | Compare the product-owned TH04 MAIN custom-entity API with pinned headers. |
| [probes/probe_th04_native_main_decomp_header.py](../probes/probe_th04_native_main_decomp_header.py) | command | Compare TH04 MAIN's local decompilation helpers with pinned ReC98. |
| [probes/probe_th04_native_main_demo_header.py](../probes/probe_th04_native_main_demo_header.py) | command | Compare the product-owned TH04 MAIN demo API header with ReC98. |
| [probes/probe_th04_native_main_dialog_header.py](../probes/probe_th04_native_main_dialog_header.py) | command | Compare the product-owned TH04 MAIN dialog API with pinned headers. |
| [probes/probe_th04_native_main_dialog_storage.py](../probes/probe_th04_native_main_dialog_storage.py) | command | Probe the maintained TH04 MAIN dialog DATA/BSS storage owners. |
| [probes/probe_th04_native_main_drawpoint_header.py](../probes/probe_th04_native_main_drawpoint_header.py) | command | Compare the product-owned TH04 MAIN drawpoint API with ReC98. |
| [probes/probe_th04_native_main_ems_header.py](../probes/probe_th04_native_main_ems_header.py) | command | Compare the product-owned TH04 MAIN EMS/CDG API with pinned headers. |
| [probes/probe_th04_native_main_end_header.py](../probes/probe_th04_native_main_end_header.py) | command | Compare the product-owned TH04 MAIN end API with pinned headers. |
| [probes/probe_th04_native_main_enemy_header.py](../probes/probe_th04_native_main_enemy_header.py) | command | Compare the product-owned TH04 MAIN enemy API header with ReC98. |
| [probes/probe_th04_native_main_frames.py](../probes/probe_th04_native_main_frames.py) | command | Compile and execute a DOS ABI probe for MAIN frame-counter storage. |
| [probes/probe_th04_native_main_gather.py](../probes/probe_th04_native_main_gather.py) | command | Compare the product-owned TH04 MAIN gather API with pinned headers. |
| [probes/probe_th04_native_main_hiscore_header.py](../probes/probe_th04_native_main_hiscore_header.py) | command | Compare the product-owned TH04 MAIN hiscore API with the pinned header. |
| [probes/probe_th04_native_main_input_header.py](../probes/probe_th04_native_main_input_header.py) | command | Compare the product-owned TH04 MAIN input API header with ReC98. |
| [probes/probe_th04_native_main_inputvar_header.py](../probes/probe_th04_native_main_inputvar_header.py) | command | Compare the product-owned TH04 MAIN inputvar API with ReC98. |
| [probes/probe_th04_native_main_item.py](../probes/probe_th04_native_main_item.py) | command | Compare the product-owned TH04 MAIN item API with pinned headers. |
| [probes/probe_th04_native_main_link.py](../probes/probe_th04_native_main_link.py) | command | Compile and link the TH04 MAIN product; used by `build.py`. |
| [probes/probe_th04_native_main_manifest.py](../probes/probe_th04_native_main_manifest.py) | command | Audit the ordered TH04 MAIN native-link frontier without linking it. |
| [probes/probe_th04_native_main_midboss.py](../probes/probe_th04_native_main_midboss.py) | command | Compare the product-owned TH04 MAIN midboss API with pinned headers. |
| [probes/probe_th04_native_main_mpn_header.py](../probes/probe_th04_native_main_mpn_header.py) | command | Compare the product-owned TH04 MAIN MPN format API with pinned headers. |
| [probes/probe_th04_native_main_null.py](../probes/probe_th04_native_main_null.py) | command | Compare the product-owned TH04 MAIN null-callback API with pinned headers. |
| [probes/probe_th04_native_main_overlay_header.py](../probes/probe_th04_native_main_overlay_header.py) | command | Compare the product-owned TH04 MAIN overlay API with pinned headers. |
| [probes/probe_th04_native_main_pattern_header.py](../probes/probe_th04_native_main_pattern_header.py) | command | Compare the product-owned TH04 MAIN pattern table with the pinned header. |
| [probes/probe_th04_native_main_pellet_r_header.py](../probes/probe_th04_native_main_pellet_r_header.py) | command | Compare the product-owned TH04 MAIN pellet-render API with ReC98. |
| [probes/probe_th04_native_main_phase.py](../probes/probe_th04_native_main_phase.py) | command | Compare the product-owned TH04 MAIN phase constants with pinned headers. |
| [probes/probe_th04_native_main_platform_x86.py](../probes/probe_th04_native_main_platform_x86.py) | command | Compare product-owned TH04 platform/x86 real-mode headers with pinned headers. |
| [probes/probe_th04_native_main_playchar.py](../probes/probe_th04_native_main_playchar.py) | command | Compare the product-owned TH04 MAIN play-character API with pinned headers. |
| [probes/probe_th04_native_main_player.py](../probes/probe_th04_native_main_player.py) | command | Compare the product-owned TH04 MAIN player API with the pinned headers. |
| [probes/probe_th04_native_main_player_combat_headers.py](../probes/probe_th04_native_main_player_combat_headers.py) | command | Compare product-owned TH04 MAIN player/combat format headers. |
| [probes/probe_th04_native_main_player_move_header.py](../probes/probe_th04_native_main_player_move_header.py) | command | Compare the product-owned TH04 MAIN player-move API with ReC98. |
| [probes/probe_th04_native_main_playfld.py](../probes/probe_th04_native_main_playfld.py) | command | Compare the product-owned TH04 MAIN playfield API with pinned headers. |
| [probes/probe_th04_native_main_playperf_header.py](../probes/probe_th04_native_main_playperf_header.py) | command | Compare the product-owned TH04 MAIN playperf API with pinned headers. |
| [probes/probe_th04_native_main_pointnum_header.py](../probes/probe_th04_native_main_pointnum_header.py) | command | Compare the product-owned TH04 MAIN point-number API with pinned headers. |
| [probes/probe_th04_native_main_product_sources.py](../probes/probe_th04_native_main_product_sources.py) | command | Compile every maintained TH04 MAIN C/C++ source in a product-only tree. |
| [probes/probe_th04_native_main_quit.py](../probes/probe_th04_native_main_quit.py) | command | Compile and execute a DOS ABI probe for MAIN quit state. |
| [probes/probe_th04_native_main_rank.py](../probes/probe_th04_native_main_rank.py) | command | Compare the product-owned TH04 MAIN rank API with pinned headers. |
| [probes/probe_th04_native_main_score.py](../probes/probe_th04_native_main_score.py) | command | Compare the product-owned TH04 MAIN score API with pinned headers. |
| [probes/probe_th04_native_main_scoredat_header.py](../probes/probe_th04_native_main_scoredat_header.py) | command | Compare the product-owned TH04 MAIN scoredat header with ReC98. |
| [probes/probe_th04_native_main_scroll.py](../probes/probe_th04_native_main_scroll.py) | command | Validate the product-owned TH04 MAIN scroll API and BSS owners. |
| [probes/probe_th04_native_main_shiftjis_fns.py](../probes/probe_th04_native_main_shiftjis_fns.py) | command | Compare the product-owned TH04 Shift-JIS filename macro surface. |
| [probes/probe_th04_native_main_shiftjis_header.py](../probes/probe_th04_native_main_shiftjis_header.py) | command | Compare the product-owned TH04 MAIN Shift-JIS header with ReC98. |
| [probes/probe_th04_native_main_slowdown.py](../probes/probe_th04_native_main_slowdown.py) | command | Compile and execute a DOS ABI probe for MAIN slowdown state. |
| [probes/probe_th04_native_main_sound_header.py](../probes/probe_th04_native_main_sound_header.py) | command | Compare the product-owned TH04 sound header ABI with the pinned scaffold. |
| [probes/probe_th04_native_main_spark.py](../probes/probe_th04_native_main_spark.py) | command | Compare the product-owned TH04 MAIN spark API with pinned headers. |
| [probes/probe_th04_native_main_splash_header.py](../probes/probe_th04_native_main_splash_header.py) | command | Compare the product-owned TH04 MAIN item-splash API with pinned headers. |
| [probes/probe_th04_native_main_stage.py](../probes/probe_th04_native_main_stage.py) | command | Compare the product-owned TH04 MAIN stage callback API with pinned headers. |
| [probes/probe_th04_native_main_stage_bonus_header.py](../probes/probe_th04_native_main_stage_bonus_header.py) | command | Compare the product-owned TH04 MAIN stage-bonus API with its pinned header. |
| [probes/probe_th04_native_main_stage_stages_header.py](../probes/probe_th04_native_main_stage_stages_header.py) | command | Compare the product-owned TH04 MAIN stage-render API with ReC98. |
| [probes/probe_th04_native_main_state_owners.py](../probes/probe_th04_native_main_state_owners.py) | command | Assemble the maintained TH04 MAIN DATA/BSS state owners. |
| [probes/probe_th04_native_main_std_header.py](../probes/probe_th04_native_main_std_header.py) | command | Compare the product-owned TH04 MAIN stage-format API with the pinned header. |
| [probes/probe_th04_native_main_tile.py](../probes/probe_th04_native_main_tile.py) | command | Compare the product-owned TH04 MAIN tile API with pinned headers. |
| [probes/probe_th04_native_main_vector_header.py](../probes/probe_th04_native_main_vector_header.py) | command | Compare the product-owned TH04 MAIN vector API with the pinned header. |
| [probes/probe_th04_native_maine_link.py](../probes/probe_th04_native_maine_link.py) | command | Compile and link the TH04 OP or MAINE product; used by `build.py`. |
| [probes/probe_th04_native_op_link.py](../probes/probe_th04_native_op_link.py) | command | Build the OP product through the OP/MAINE link probe; used by `build.py`. |
| [probes/probe_th04_native_source_compile.py](../probes/probe_th04_native_source_compile.py) | command | Compile the current TH04 OP, MAINE, and shared C/C++ source without ReC98 headers. |
| [probes/probe_th04_native_zun_parts.py](../probes/probe_th04_native_zun_parts.py) | command | Build ZUN's maintained COM parts without historical target/snapshot inputs. |
| [product_input_fingerprint.py](../product_input_fingerprint.py) | support | Compute validated product/cache input identities. |
| [windows/Build-TH04.ps1](../windows/Build-TH04.ps1) | command | English Windows-to-WSL DOS build progress, validated fast reuse, normal/cold/launch options. |
| [windows/build-th04.cmd](../windows/build-th04.cmd) | command | Forward command-line arguments and exit status to Build-TH04.ps1. |
