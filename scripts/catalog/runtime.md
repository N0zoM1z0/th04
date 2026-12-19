# Emulator scenarios, images, checkpoints and fault observers

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [prepare_product_hdi.py](../prepare_product_hdi.py) | command | Prepare a disposable original-data image with verified source or original products. |
| [probes/attest_th04_continue_checkpoints.py](../probes/attest_th04_continue_checkpoints.py) | command | Attest original player/Game Over/Continue code-fetch, caller and complete memory evidence at the consumed-input boundary. |
| [probes/attest_th04_dialog_checkpoints.py](../probes/attest_th04_dialog_checkpoints.py) | command | Attest original STD/dialog/player code-fetch, caller and memory evidence without conflating input boundaries. |
| [probes/attest_th04_stage3_route.py](../probes/attest_th04_stage3_route.py) | command | Attest continuous Stage3 inputs, bounded observers, own private Midboss stores and process RNG. |
| [probes/attest_th04_stage_clear.py](../probes/attest_th04_stage_clear.py) | command | Attest actual post-score Stage2 exit, own-MZ cleanup/init and the first complete Stage3 update. |
| [probes/build_th04_cpu_fault_emulator.py](../probes/build_th04_cpu_fault_emulator.py) | command | Build a private, pinned DOSBox-X observer without changing game bytes. |
| [probes/build_th04_demo_emulator.py](../probes/build_th04_demo_emulator.py) | command | Build a resource-limited pinned read-only normal-core demo observer. |
| [probes/calibrate_th04_cpu_fault_emulator.py](../probes/calibrate_th04_cpu_fault_emulator.py) | command | Falsify a private emulator observer using an independent DIV-zero COM. |
| [probes/capture_th04_dos_demos.py](../probes/capture_th04_dos_demos.py) | command | Capture ordinary bundled DOS demos after replay input and at the terminal decision. |
| [probes/capture_th04_dos_ordinary_prefix.py](../probes/capture_th04_dos_ordinary_prefix.py) | command | Capture ordinary DOS through original OP using observed menu-count keyboard API input. |
| [probes/capture_th04_dos_sparse_fonts.py](../probes/capture_th04_dos_sparse_fonts.py) | command | Capture sparse original or own-MZ/MAP source MAIN font/video/RAM samples and optional declared-stage actor streams. |
| [probes/capture_th04_pi_route.py](../probes/capture_th04_pi_route.py) | command | Capture one fixed route through MAIN and MAINE in DOSBox-X, for the original or a product build. |
| [probes/check_th04_carpet_image_table.py](../probes/check_th04_carpet_image_table.py) | command | Check the complete initialized Stage4 carpet table against pinned MAIN instructions and data. |
| [probes/check_th04_library.py](../probes/check_th04_library.py) | command | Run the original library routines and the product replacements on the same inputs in a CPU and compare everything they do. |
| [probes/check_th04_midboss4_initial_state.py](../probes/check_th04_midboss4_initial_state.py) | command | Check the Stage4 midboss toggle initializer and DATA ownership against pinned MAIN. |
| [probes/check_th04_super_put.py](../probes/check_th04_super_put.py) | command | Run the original and the product super_put() on the same sprites in a CPU. |
| [probes/compare_th04_bounded_ordinary.py](../probes/compare_th04_bounded_ordinary.py) | command | Compare actual after-update ordinary prefixes with complete actor/RNG/terminal identity gates. |
| [probes/compare_th04_demo_dgroup.py](../probes/compare_th04_demo_dgroup.py) | command | Compare complete demo pools and optional attested global states against ordinary trace controls. |
| [probes/compare_th04_demo_video.py](../probes/compare_th04_demo_video.py) | command | Compare complete raw video streams and programmed GDC state with ordinary trace controls. |
| [probes/compare_th04_dos_demos.py](../probes/compare_th04_dos_demos.py) | command | Reject incomplete/reset-mismatched demo traces and report the first logical divergence. |
| [probes/compare_th04_dos_ordinary_prefix.py](../probes/compare_th04_dos_ordinary_prefix.py) | command | Admit ordinary DOS prefixes by input and entry RNG before reporting state differences. |
| [probes/compare_th04_dos_popup.py](../probes/compare_th04_dos_popup.py) | command | Compare complete popup and BGM text rows and popup state at ordinary boundaries with separate owner verdicts. |
| [probes/compare_th04_dos_process_route.py](../probes/compare_th04_dos_process_route.py) | command | Compare MAIN Quit, original MAINE and fresh OP menu entries, prefix pools, resident bytes and physical saves. |
| [probes/compare_th04_dos_title_entries.py](../probes/compare_th04_dos_title_entries.py) | command | Compare title state and whole rows with actual original BB code-entry arguments; supersedes after-scroll reconstruction. |
| [probes/compare_th04_dos_title_pictures.py](../probes/compare_th04_dos_title_pictures.py) | command | Compare complete declared native RGB pictures with original live font and raw video at an explicit actor or score-return phase. |
| [probes/compare_th04_dos_titles.py](../probes/compare_th04_dos_titles.py) | command | Historical v1450 callback replay: BB calls reconstructed from after-scroll state are invalidated; use actual entry reader. State/row observations remain scoped. |
| [probes/compare_th04_ordinary_pools.py](../probes/compare_th04_ordinary_pools.py) | command | Compare complete ordinary actor pools against pinned scalar controls and target/MAP owners. |
| [probes/compare_th04_ordinary_video.py](../probes/compare_th04_ordinary_video.py) | command | Compare complete ordinary VRAM/palettes/display state with independent scalar controls. |
| [probes/compare_th04_pi_route.py](../probes/compare_th04_pi_route.py) | command | Compare two route captures row by row, with saved files. |
| [probes/compare_th04_stage3_route.py](../probes/compare_th04_stage3_route.py) | command | Compare continuous Stage3 DOS and native state, pools and private Midboss bytes. |
| [probes/compare_th04_stage_clear.py](../probes/compare_th04_stage_clear.py) | command | Compare complete DOS/native Stage2 clear and Stage3 entry pools/state/input/RNG while retaining key/GDC failures. |
| [probes/fixtures/pc98_keyboard_repeat.asm](../probes/fixtures/pc98_keyboard_repeat.asm) | fixture | Authored COM that reads two BIOS break/make cycles while one physical Shot press remains held. |
| [probes/fixtures/pc98_keyboard_stalled.asm](../probes/fixtures/pc98_keyboard_stalled.asm) | fixture | Authored COM that holds interrupts disabled until unread UART data stalls a queued second byte, then observes normal admission and release. |
| [probes/fixtures/pc98_keyboard_uart.asm](../probes/fixtures/pc98_keyboard_uart.asm) | fixture | Authored COM fixture that reads BIOS keys and controls IF to distinguish UART readiness from BIOS admission. |
| [probes/inspect_th04_cpu_fault_trace.py](../probes/inspect_th04_cpu_fault_trace.py) | command | Decode private MAIN exception frames without claiming normal gameplay. |
| [probes/inspect_th04_demo_snapshots.py](../probes/inspect_th04_demo_snapshots.py) | command | Read back DGROUP snapshots against complete ordinary demos and diagnose actor differences. |
| [probes/inspect_th04_emulator_cpu_fault.py](../probes/inspect_th04_emulator_cpu_fault.py) | command | Locate emulator-side CPU faults in attested, unmodified native MAIN code. |
| [probes/inspect_th04_handoff_trace.py](../probes/inspect_th04_handoff_trace.py) | command | Inspect private MAIN cleanup and MAINE initialization checkpoints. |
| [probes/inspect_th04_main_graphics_trace.py](../probes/inspect_th04_main_graphics_trace.py) | command | Check MPN and four-plane VRAM checkpoints from a private MAIN run. |
| [probes/inspect_th04_play_trace.py](../probes/inspect_th04_play_trace.py) | command | Reduce private MAIN state records; this is bounded gameplay evidence. |
| [probes/pc98_keyboard_clock.py](../probes/pc98_keyboard_clock.py) | support | Attest actual ELF operands and complete timer transactions before deriving pending-credit keyboard time; retain raw clocks and exact archive readers. |
| [probes/pc98_keyboard_clock_gdb.py](../probes/pc98_keyboard_clock_gdb.py) | support | Record every keyboard tick and separate receive/read events while delivering physical keys at an observed timer seam. |
| [probes/pc98_keyboard_clock_support.py](../probes/pc98_keyboard_clock_support.py) | support | Observe timer entry, the actual tick hardware write, CPU budget credit, queue normalization and return without clock assignments. |
| [probes/pc98_keyboard_device_gdb.py](../probes/pc98_keyboard_device_gdb.py) | support | Observe actual timer gates, UART overrun/restart and independent BIOS writes in authored keyboard scenarios. |
| [probes/pc98_keyboard_isr_cpu.py](../probes/pc98_keyboard_isr_cpu.py) | support | Execute captured IRQ1 ROM-tail instructions with an independent CPU while excluding V86 protection and physical timing claims. |
| [probes/pc98_keyboard_repeat_gdb.py](../probes/pc98_keyboard_repeat_gdb.py) | support | Cross-check software BIOS store observations against independent hardware writes during a held-key fixture. |
| [probes/pc98_keyboard_uart_gdb.py](../probes/pc98_keyboard_uart_gdb.py) | support | Observe serialized keyboard reception, IRQ requests and BIOS stores while preserving guest state across real input API calls. |
| [probes/pc98_sampler_cpu.py](../probes/pc98_sampler_cpu.py) | support | Replay independently sampled BIOS bytes through pinned original MAIN instructions without seeding an expected input latch. |
| [probes/prepare_th04_good_ending.py](../probes/prepare_th04_good_ending.py) | command | Prepare a private seeded Good Ending, with source-built MAINE/OP/ZUN. |
| [probes/prepare_th04_main_diagnostic_hdi.py](../probes/prepare_th04_main_diagnostic_hdi.py) | command | Prepare a native MAIN candidate in a disposable PC-98 HDI. |
| [probes/prepare_th04_maine_diagnostic_hdi.py](../probes/prepare_th04_maine_diagnostic_hdi.py) | command | Prepare a native OP or MAINE candidate in a disposable PC-98 HDI. |
| [probes/prepare_th04_native_zun_hdi.py](../probes/prepare_th04_native_zun_hdi.py) | command | Place source-only packed ZUN.COM in a disposable pinned TH04 PC-98 HDI. |
| [probes/prepare_th04_op_diagnostic_hdi.py](../probes/prepare_th04_op_diagnostic_hdi.py) | command | Place a statically audited native OP.EXE in a disposable TH04 HDI. |
| [probes/prepare_th04_op_phase_hdi.py](../probes/prepare_th04_op_phase_hdi.py) | command | Add reversible GAME.BAT phase markers to an attested private OP HDI. |
| [probes/prepare_th04_primary_cpu_debugger.py](../probes/prepare_th04_primary_cpu_debugger.py) | command | Attest a CPU exception debugger for the unchanged primary DOSBox-X. |
| [probes/probe_pc98_keyboard_layout.py](../probes/probe_pc98_keyboard_layout.py) | command | Attest keyboard/PIC host offsets with the pinned compiler, actual ELF sizes and instruction operands. |
| [probes/probe_th04_demo_video_layout.py](../probes/probe_th04_demo_video_layout.py) | command | Attest retained emulator host video layout with a small pinned-compiler/archive/ELF probe. |
| [probes/probe_th04_hdi_active_dev_remnants.py](../probes/probe_th04_hdi_active_dev_remnants.py) | command | Audit active files/archives in pinned HDI for TH04 development remnants. |
| [probes/probe_th04_hdi_allocated_slack.py](../probes/probe_th04_hdi_allocated_slack.py) | command | Scan allocated FAT12 file/directory slack for final TH04 blocker remnants. |
| [probes/probe_th04_hdi_deleted_builds.py](../probes/probe_th04_hdi_deleted_builds.py) | command | Forensically check the pinned TH01-TH05 HDI for recoverable alternate TH04 builds. |
| [probes/probe_th04_hdi_partial_trial_remnants.py](../probes/probe_th04_hdi_partial_trial_remnants.py) | command | Scan every FAT-free run in the pinned HDI for partial TH04 trial remnants. |
| [probes/probe_th04_hdi_raw_code_remnants.py](../probes/probe_th04_hdi_raw_code_remnants.py) | command | Scan FAT-free HDI runs for anonymous raw-code remnants of final TH04 blockers. |
| [probes/probe_th04_native_heap_runtime.py](../probes/probe_th04_native_heap_runtime.py) | command | Run a small DOS heap lifecycle program against the TH04-local owner. |
| [probes/probe_th04_native_pack_put_runtime.py](../probes/probe_th04_native_pack_put_runtime.py) | command | Exercise clipped TH04 packed-pixel rows with four fake VRAM planes. |
| [probes/probe_th04_native_pi_decode_runtime.py](../probes/probe_th04_native_pi_decode_runtime.py) | command | Compare TH04-local packed PI decoding with a pinned historical DOS oracle. |
| [probes/probe_th04_native_super_runtime.py](../probes/probe_th04_native_super_runtime.py) | command | Run a TH04-only BFNT sprite lifecycle and fake-VRAM DOS differential. |
| [probes/reduce_pc98_keyboard_repeat.py](../probes/reduce_pc98_keyboard_repeat.py) | command | Verify internal repeat calls, keyboard counters and six independent BIOS write-time comparisons. |
| [probes/reduce_pc98_keyboard_uart.py](../probes/reduce_pc98_keyboard_uart.py) | command | Verify UART queue timing and CLI/STI admission controls without generalizing the real-mode fixture to TH04 V86 timing. |
| [probes/reduce_th04_keyboard_admission.py](../probes/reduce_th04_keyboard_admission.py) | command | Bind original V86 request/repeat FIFO bytes to UART, IRQ, BIOS and independently observed sampler records; retain PIC bookkeeping discontinuities. |
| [probes/reduce_th04_original_epoch.py](../probes/reduce_th04_original_epoch.py) | command | Audit original UART/PIC/CPU dispatch on a complete canonical timer clock without fitting BIOS latency or a boot epoch. |
| [probes/reduce_th04_original_isr.py](../probes/reduce_th04_original_isr.py) | command | Audit original IRQ1 monitor/BIOS/EOI/IRET phases, canonical counters and independent ROM-tail state restoration without fitting a delay. |
| [probes/reduce_th04_original_pic.py](../probes/reduce_th04_original_pic.py) | command | Audit original V86 PIC dispatch and BIOS/EOI snapshots while keeping cascade arbitration and elapsed timing claims bounded. |
| [probes/replay_th04_zun_runtime_inventory.py](../probes/replay_th04_zun_runtime_inventory.py) | command | Drop unused EMU/MATHS from TH04 ZUN resident and inventory pulled CT modules. |
| [probes/run_pc98_keyboard_clock.py](../probes/run_pc98_keyboard_clock.py) | command | Compare actual keyboard delivery at the PIC tick write and after the complete timer transaction on the pinned emulator. |
| [probes/run_pc98_keyboard_device.py](../probes/run_pc98_keyboard_device.py) | command | Run authored repeat or stalled-receiver scenarios and observe every keyboard timer call on the pinned emulator. |
| [probes/run_pc98_keyboard_repeat.py](../probes/run_pc98_keyboard_repeat.py) | command | Run an authored fixture that holds Shot through two actual keyboard repeats before requesting release. |
| [probes/run_pc98_keyboard_uart.py](../probes/run_pc98_keyboard_uart.py) | command | Run an authored internal-DOS UART/IRQ/BIOS fixture on one pinned, muted PC-98 emulator. |
| [probes/run_th04_maine_diagnostic_hdi.py](../probes/run_th04_maine_diagnostic_hdi.py) | command | Replay a private OP or MAINE HDI probe under pinned DOSBox-X. |
| [probes/run_th04_op_diagnostic_hdi.py](../probes/run_th04_op_diagnostic_hdi.py) | command | Run a private TH04 OP HDI probe under the pinned DOSBox-X emulator. |
| [probes/run_th04_zun_diagnostic_hdi.py](../probes/run_th04_zun_diagnostic_hdi.py) | command | Run the disposable TH04-only packed ZUN candidate under PC-98 DOSBox-X. |
| [probes/th04_cpu_fault_fixture.asm](../probes/th04_cpu_fault_fixture.asm) | fixture | Private real-mode DIV-zero observer calibration; never install in game media. |
| [probes/th04_demo_dgroup.py](../probes/th04_demo_dgroup.py) | support | Decode complete compressed DGROUP streams with order, address and stage validation. |
| [probes/th04_demo_dgroup_stream.gdb](../probes/th04_demo_dgroup_stream.gdb) | fixture | Read full demo DGROUP or attested VRAM/palette/GDC at frame-counter writes through termination. |
| [probes/th04_demo_globals.py](../probes/th04_demo_globals.py) | support | Attest 22 pointer-free demo state owners using original and linked candidate instruction operands. |
| [probes/th04_demo_host_ram.py](../probes/th04_demo_host_ram.py) | support | Read conventional emulator host RAM with an independent read-only VM86 page walk. |
| [probes/th04_demo_snapshot.gdb](../probes/th04_demo_snapshot.gdb) | fixture | Observe stage-frame writes in host RAM and take read-only DGROUP diagnostic snapshots. |
| [probes/th04_demo_video.py](../probes/th04_demo_video.py) | support | Read/decode complete two-page PC-98 VRAM, palettes and GDC without guest memory accessors. |
| [probes/th04_dialog_checkpoints_gdb.py](../probes/th04_dialog_checkpoints_gdb.py) | support | Read original pre-Boss code-fetch checkpoints, conventional memory and raw video without guest writes. |
| [probes/th04_dos_boot.py](../probes/th04_dos_boot.py) | support | Validate actual DOS load-and-go entries, complete entry images, parent PSP and OP counter ownership. |
| [probes/th04_dos_process.py](../probes/th04_dos_process.py) | support | Resolve conventional DOS process ownership from complete MCB, PSP and environment evidence. |
| [probes/th04_dos_route.py](../probes/th04_dos_route.py) | support | Validate actual overlay images/generations, real Quit keys, shared resident use and full score checksums. |
| [probes/th04_font_checkpoints_gdb.py](../probes/th04_font_checkpoints_gdb.py) | support | Observe declared same-boundary live PC-98 font, video and DGROUP without changing CPU context. |
| [probes/th04_keyboard_admission_gdb.py](../probes/th04_keyboard_admission_gdb.py) | support | Observe wrapped input requests, UART/PIC delivery, internal repeats and BIOS stores through read-only host breakpoints. |
| [probes/th04_ordinary_continue.py](../probes/th04_ordinary_continue.py) | support | Attest Continue counter ownership and verify release-first input, natural last-life restoration and resumed gameplay. |
| [probes/th04_ordinary_dgroup.py](../probes/th04_ordinary_dgroup.py) | support | Decode every ordinary DGROUP record with strict framing, stage and gzip integrity. |
| [probes/th04_ordinary_dgroup_gdb.py](../probes/th04_ordinary_dgroup_gdb.py) | support | Observe full ordinary DGROUP after actor updates through read-only mapped host RAM. |
| [probes/th04_ordinary_generation.py](../probes/th04_ordinary_generation.py) | support | Partition actual MAIN generations without relabeling and validate frame/RNG provenance. |
| [probes/th04_ordinary_keyboard.gdb](../probes/th04_ordinary_keyboard.gdb) | fixture | Queue keyboard device events after observed original OP menu ticks with guest-state preservation checks. |
| [probes/th04_ordinary_process_gdb.py](../probes/th04_ordinary_process_gdb.py) | support | Observe actual guest software INT21 requests and subsequent MCB/PSP-owned activity without guest service calls. |
| [probes/th04_ordinary_second_main.py](../probes/th04_ordinary_second_main.py) | support | Validate second MAIN initialization, actual input, complete DGROUP pools and terminal state. |
| [probes/th04_ordinary_video.py](../probes/th04_ordinary_video.py) | support | Decode full ordinary video blocks with strict frame/load/stage and gzip checks. |
| [probes/th04_original_epoch_gdb.py](../probes/th04_original_epoch_gdb.py) | support | Join complete timer transactions, keyboard ticks and delayed PIC-check callbacks in a bounded original V86 window. |
| [probes/th04_original_isr_gdb.py](../probes/th04_original_isr_gdb.py) | support | Observe distinct protected-monitor and V86 BIOS IRQ1 returns, ROM/stack, port reads and guest EOI without changing guest state. |
| [probes/th04_original_pic_gdb.py](../probes/th04_original_pic_gdb.py) | support | Observe original MAIN PIC controllers, CPU dispatch guards and separate BIOS/EOI boundaries without guest accessors or clock fitting. |
| [probes/th04_primary_cpu_fault.gdb](../probes/th04_primary_cpu_fault.gdb) | fixture | Run the primary-emulator fault observer with configured symbols/event inputs. |
| [probes/th04_product_surface.py](../probes/th04_product_surface.py) | support | Attest a same-run four-product source cohort and derive OP counter hooks from its own MAP and bytes. |
| [probes/th04_route_observer.inl](../probes/th04_route_observer.inl) | support | DOSBox-X observer for the route capture: fixed input and per-frame game state. |
| [probes/th04_sampler_scalars_gdb.py](../probes/th04_sampler_scalars_gdb.py) | support | Record original post-load AH values with a lazy rotating hardware watchpoint chain in the existing sampler slot. |
| [probes/th04_score_video_checkpoints_gdb.py](../probes/th04_score_video_checkpoints_gdb.py) | support | Observe original complete video, font and DGROUP at the actual score-return instruction boundary. |
| [probes/th04_sparse_profile.py](../probes/th04_sparse_profile.py) | support | Validate sparse observer fields, frame store, score return, initialization and GameOver seams against the executing MAIN and its own MAP. |
| [probes/th04_stage_inputs_gdb.py](../probes/th04_stage_inputs_gdb.py) | support | Queue real keyboard edges one loop ahead, verify actual input samples and preserve an unexpected Game Over witness. |
| [probes/th04_stage_waits.py](../probes/th04_stage_waits.py) | support | Attest own-file Stage2 Continue/dialogue calls, CPU/full-memory and actual player-input ownership. |
| [probes/th04_stage_waits_gdb.py](../probes/th04_stage_waits_gdb.py) | support | Capture Stage2 blocking call/return/player checkpoints with five persistent read-only watchpoints. |
| [probes/th04_title_draw_checkpoints_gdb.py](../probes/th04_title_draw_checkpoints_gdb.py) | support | Record original BB code-entry registers, caller and scroll state on declared updates. |
| [probes/th04_title_draw_stream_gdb.py](../probes/th04_title_draw_stream_gdb.py) | support | Stream actual original BB entry arguments across all armed ordinary update intervals. |
| [probes/verify_pc98_input_bytes.py](../probes/verify_pc98_input_bytes.py) | command | Compare live keyboard/Shift/joystick byte callbacks with unchanged original sampler instructions and compiled semantic defects. |
| [probes/verify_pc98_keyboard_device.py](../probes/verify_pc98_keyboard_device.py) | support | Compare a source-bound native keyboard component with every recorded request, timer tick, receive callback and CPU data read. |
| [probes/verify_pc98_keyboard_irq.py](../probes/verify_pc98_keyboard_irq.py) | support | Compare separate UART requests, actual CPU interrupt acceptance and BIOS reads with source-bound native pending-IRQ ownership. |
| [runtime/fixtures/good_ending.asm](../runtime/fixtures/good_ending.asm) | fixture | Private resident seed for real MAINE Ending tests; bypasses OP/gameplay initialization. |
| [runtime/fixtures/pi_route.asm](../runtime/fixtures/pi_route.asm) | support | Stand-in OP.EXE for the route capture: seeds the resident and starts MAIN or MAINE. |
| [runtime/verify_dos_gaiji.py](../runtime/verify_dos_gaiji.py) | command | Compare original and linked DOS Gaiji writes, port order and far-call return state across WORD address boundaries. |
| [runtime/verify_dos_hud_popup.py](../runtime/verify_dos_hud_popup.py) | command | Execute original MAIN popup, CRT and text instructions at two load segments with complete TRAM and ABI observations. |
| [runtime/verify_dos_hud_titles.py](../runtime/verify_dos_hud_titles.py) | support | Execute original title, CRT, text and BB instructions with guarded GRCG hardware and complete plane observations. |
| [runtime/verify_dos_popup_score.py](../runtime/verify_dos_popup_score.py) | command | Execute original popup and following score drain to observe retained bonus ownership at the return boundary. |
| [runtime/verify_dos_smem_page_copy.py](../runtime/verify_dos_smem_page_copy.py) | command | Compare original and linked DOS SMEM allocation, release, shared HMEM boundaries and complete page-copy memory with seeded DOS/I/O replies. |
| [runtime/verify_dos_text_gaiji.py](../runtime/verify_dos_text_gaiji.py) | command | Compare original and linked DOS text Gaiji memory, store order, wrapped attribute counts and far-call return state. |
| [runtime/verify_dos_vsync_lifecycle.py](../runtime/verify_dos_vsync_lifecycle.py) | command | Compare relocated original and linked DOS START/IRQ instructions, including a seeded IRQ during BIOS query. |
| [runtime/verify_dos_vsync_wait.py](../runtime/verify_dos_vsync_wait.py) | command | Compare original and linked DOS owner-dispatched VSync waits, word operands, ordered GDC reads and actual IRQ/IRET controls. |
| [runtime/verify_gaiji_io_clock.py](../runtime/verify_gaiji_io_clock.py) | command | Verify original OP Gaiji port counts, complete relocated hooks and elapsed I/O clocks across CPU/delay controls. |
| [runtime/verify_op_irq_clock.py](../runtime/verify_op_irq_clock.py) | command | Verify every original OP IRQ increment and armed callback against complete counter/GDC streams and derived raster phases. |
| [runtime/verify_op_loading_clock.py](../runtime/verify_op_loading_clock.py) | command | Verify original OP loading phases, guest DOS return frames and fractional clocks; reject incomplete zero-exit captures. |
| [runtime/verify_op_startup_clock.py](../runtime/verify_op_startup_clock.py) | command | Verify original FM86 OP startup, cold PMD installation and complete GDC clocks with rejecting mutations. |
| [runtime/verify_op_vsync_lifecycle.py](../runtime/verify_op_vsync_lifecycle.py) | command | Execute original installed VSYNC START and IRQ instructions under typed BIOS responses; preserve nonzero cadence phase across load/mode controls. |
| [runtime/verify_op_wait_clock.py](../runtime/verify_op_wait_clock.py) | command | Verify original OP busy-measure, reset and inherited IRQ-counter waits across CPU and BGM-off controls. |
| [shared_runtime.py](../shared_runtime.py) | command | Repository-local forwarding entrypoint; Factory MCP is not required. |
| [smoke_oracles.py](../smoke_oracles.py) | command | Exercise Oracle dimensions with private TH01-TH05 positive/negative controls. |
| [smoke_runtime.py](../smoke_runtime.py) | command | Attest and smoke-test the pinned headless DOSBox-X PC-98 baseline. |
