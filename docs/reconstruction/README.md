# Reconstruction evidence notes

[Portable data preparation](product/TH04_PORTABLE_DATA_PREPARATION.md) records the installed-file importer, generated HDI geometry and published-EXE runtime comparison.

[Portable audio synthesis fidelity](product/TH04_PORTABLE_AUDIO_FIDELITY.md) records the repeated-attack defect, independent FM/SSG calibration, alias suppression and current Windows acceptance.

[Portable audio profile and Stage 3 quiet passages](product/TH04_PORTABLE_AUDIO_PROFILE.md) records complete sound-profile launch wiring, loop/flow controls and physical-audio limits.
- [Windows x64 background functional smoke and runtime patches](product/TH04_WINDOWS_FUNCTIONAL_SMOKE.md) — functional scope, replay and manual preview.

[Portable MAINE UI and seamless invincibility](product/TH04_PORTABLE_UI_AND_INVINCIBILITY.md) routes Ending/name-entry performance, exact component comparisons, saved scores and the fully guarded hit gate.

[Portable rendering and Extra frame delay](product/TH04_PORTABLE_RENDER_PERFORMANCE.md) records the 2026-10-27 row/color optimizations, Windows timer A/B, original delay-reset Oracle and corrected full rendered Extra.

These notes explain bounded target observations, compiler experiments, replay
receipts, and unresolved producer questions. They support the ledgers; they do
not define current progress or exactness by themselves.

Probes that needed private inputs deleted from `.analysis/` (the v489 ReC98
snapshot, the v228 and v218 DIET round trips, old boundary exports) were
retired on 2026-12-19, among them the OP/MAINE/ZUN decoded-function replays
([acceptance plane](packed/TH04_DECODED_FUNCTION_ACCEPTANCE_V508.md)). Notes
that name them record what they showed; git history keeps the scripts.

Versioned notes are historical snapshots unless a current-state document
explicitly reaffirms a claim.
Historical .analysis/reconstruction/probes/... paths record where evidence was
produced; the expanded worktree may have been pruned after its receipt and
digests were archived. Re-run the checked-in command or restore the private
receipt archive rather than treating a missing probe directory as missing
source evidence.

## Current operation and reuse

- [PC-98 hardware reuse](../PC98_HARDWARE_REUSE.md) — fixes, measured performance, replay tools and claim limits.
- [DOS build/testing](../DOS_BUILD.md) — Windows fast builds and ordinary/invincible launchers.
- [DOS position independence](product/TH04_DOS_POSITION_INDEPENDENCE.md) — every linked reference, moved and interleaved layouts, whole-game routes against the original, and the reconstruction errors they found.
- [Product code against the original](product/TH04_ORIGINAL_CODE_REVIEW.md) — every game function the code comparison does not find, the errors fixed and why the rest differ.
- [master.lib assembly against each original](product/TH04_MASTER_LIB_ASSEMBLY.md) — every master.lib assembly routine byte-identical in MAIN, OP and MAINE, the members each program links, and what still differs.
- [Library routines against the original, in a CPU](product/TH04_LIBRARY_DIFFERENTIAL.md) — every library routine the game calls, run against the original in each program; the differences fixed and the routines ported.
- [Windows x64 background functional smoke and runtime patches](product/TH04_WINDOWS_FUNCTIONAL_SMOKE.md) — current functional scope, replay plans and manual preview.
- [Semantic/native status and TODO](../PORTING_STATUS.md) — current products, comparison priorities and scoped host validation.
- [Original/reconstructed DOS and native differential handoff](product/TH04_REPLAY_DIFFERENTIAL.md) — complete Stage2 clear/Stage3 entry, actual player input owners, full pools/RNG/video gates, retained key/GDC and collector failures, and recovery.
- [Script catalog](../../scripts/README.md) — all tools grouped by task.
- [Private artifact retention](../ANALYSIS_RETENTION.md) — protected tools/cache/input and archive recovery.

## Current open questions

[Point-number rings, lifecycle and foreground adapter](../port64/evidence/point-numbers.md) — v1373 original component controls, live pickup joins and remaining complete-picture scope.

Native host window ownership and its Windows foreground rejection: [host window](../port64/evidence/host-window.md).

- [Native host PCM output](../port64/evidence/audio-output.md) — v1353 production
  transport and fake-API/frontend verification; physical audio/timing/Lunatic
  performance/current GUI remain. Current overall frontier is [PORT64](../PORT64.md).


- [FM3 subtrack/slot ownership](../port64/evidence/pmd-fm3.md) — v1345 bounded C6/CF/C7/C8/shared pitch/effect release; PPS/external ADPCM/startup/natural routes/timing remain.

- [Primary FM feedback/operator controls](../port64/evidence/pmd-musical-fm.md#primary-feedback-and-operator-total-level-controls) — v1344 B6/B8 corpus closes; v1345 FM3 ownership is routed separately above.

- [Resident PMD frontend and real measures](../port64/evidence/pmd-resident.md) — bounded service/scene integration; remaining FM3/PPS/ADPCM, startup and natural routes.

- [Native PMD external FM effects](../port64/evidence/pmd-fm.md) — full supplied effect state/register controls, corrected board mirror and remaining musical handover/synthesis owners.
- [Original resident PMD driver/music reference](../port64/evidence/pmd-driver.md)
- [Native PMD SSG effects and music sharing](../port64/evidence/pmd-ssg.md) — effect register behavior, raw selected masks and remaining music/synthesis owners.
- [Native PMD bytecode/timer state](../port64/evidence/pmd-sequence.md) — control-state subset, original references and remaining synthesis owners.
- [Native OP/MAINE sound scene ownership](../port64/evidence/sound-scenes.md)
- [Native MAIN ordered sound and muted beeper frontend](../port64/evidence/sound-main.md)
- [Native EFS beeper parser, PC-98 IRQ and offline PCM](../port64/evidence/beeper.md)

Native product-build investigation is active. Use the live ledgers and
[`RE_HANDOFF.md`](../RE_HANDOFF.md) for current counts and acceptance. These
notes explain the remaining source and container gaps:

- [Native score registration graphics, text RAM and original-kernel controls](../PORT64.md#registration-graphics-and-text-plane)
- [Native Stage5 resource order, scrolling stars and Yuuka pre-dialogue](../PORT64.md#stage5-resources-stars-and-yuuka-pre-dialogue)
- [Native x64 migration and independently checked Stage 1 midboss](../PORT64.md#stage-1-midboss)
- [Native Stage4 resources, two midboss encounters and NPC dialogue](../PORT64.md#stage4-resources-midboss-and-npc-dialogue)
- [Native Stage3 resources, midboss and Elly pre-dialog](../PORT64.md#stage3-midboss-and-pre-elly-integration)
- [Native Stage 1 Orange state/attacks and dialog activation barrier](../PORT64.md#stage-1-orange-state-and-attacks)
- [Native Orange foreground, explosion aging, circle masks and diagnostic integration](../PORT64.md#stage-1-orange-foreground-and-native-integration)
- [Dialog VM, battle-resource reload and natural native Stage 1 flow](../PORT64.md#dialog-vm-and-natural-stage-1-boss-flow)
- [Native Stage/all-clear bonus math, ordered TRAM and single-award integration](../PORT64.md#stage-clear-and-all-clear-bonus)
- [Native DOS product build readiness and source-graph gaps](product/TH04_NATIVE_BUILD_READINESS_V1.md)
- [Native MAINE far-call ABI trap and repair](product/TH04_NATIVE_FAR_CALL_ABI_V856.md)
- [Native PC-98 scroll and GRCG rectangle owners](product/TH04_NATIVE_SCROLL_BOX_V858.md)
- [Native PI cleanup owner and segment-pointer compiler probe](product/TH04_NATIVE_PI_FREE_V859.md)
- [Standalone PI slot lifetime after the ending](product/TH04_NATIVE_PI_SLOT_LIFETIME_V1224.md)
- [Native Ending CDG instruction ownership](product/TH04_NATIVE_ENDING_CDG_CS_V1230.md)
- [Native state-clear contamination and corner pellet](product/TH04_NATIVE_STATE_CLEAR_V1231.md)
- [Native text VRAM gaiji writers](product/TH04_NATIVE_GAIJI_TEXT_V860.md)
- [Native ordinary text character writers](product/TH04_NATIVE_TEXT_CHARACTER_V1409.md)
- [Native graphics gaiji writers](product/TH04_NATIVE_GRAPH_GAIJI_V861.md)
- [Native graphics page copy and TC4J loop scope](product/TH04_NATIVE_GRAPH_COPY_V862.md)
- [Native segmented heap and TC4J merged-return counterexample](product/TH04_NATIVE_HEAP_V863.md)
- [Native/DOS VSync wait ownership, palette waits and vector lifecycle](product/TH04_NATIVE_VSYNC_V864.md)
- [Native gaiji backup, restore, and BFNT loader](product/TH04_NATIVE_GAIJI_STORAGE_V865.md)
- [Native packed-row renderer and PI decoder handoff](product/TH04_NATIVE_PACK_PUT_V866.md)
- [Native PAR archive fixtures and DOS file service](product/TH04_NATIVE_PF_ARCHIVE_V867.md)
- [Native packed PI decoder and historical ABI/source divergence](product/TH04_NATIVE_PI_DECODE_V869.md)
- [Native BFNT sprite storage and planar renderer](product/TH04_NATIVE_SUPER_SPRITE_V870.md)
- [Native BGM beeper service, standalone MAINE link, and IRQ far-call fixup](product/TH04_NATIVE_BGM_V871.md)
- [Native OP source graph, segment grouping, and link frontier](product/TH04_NATIVE_OP_LINK_V875.md)
- [Native MAIN local header and composite-source closure](product/TH04_NATIVE_MAIN_SOURCE_CLOSURE_V882.md)
- [Native bullet drawing, maximum-pool stress and CPU budget](product/TH04_NATIVE_BULLET_LOAD_V1235.md)
- [Semantic bullet angles, group generation and TC4J signed-modulo hazard](product/TH04_SEMANTIC_BULLET_GENERATION_V1236.md)
- [Native MAIN product-source and DATA/BSS compiler frontier](product/TH04_NATIVE_MAIN_PRODUCT_FRONTIER_V1025.md)
- [Native MAIN normal-route runtime differential and input-layout lead](product/TH04_NATIVE_MAIN_STARTUP_V1074.md)
- [Native MAIN large-model far-runtime owners and v1131 frontier](product/TH04_NATIVE_MAIN_FAR_RUNTIME_V1131.md)
- [Native ZUN resident and source-composed launcher](zun/TH04_ZUN_NATIVE_SOURCE_BUILD_V880.md)
- [OP strict source blockers](op-maine/TH04_OP_STRICT_FRONTIER_V766.md)
- [MAINE strict source blockers](op-maine/TH04_MAINE_STRICT_FRONTIER_V732.md)
- [ZUN resident `_main` and `cfg_init` blockers](zun/TH04_ZUN_MAIN_V241.md)
- [ZUN mixed flat build and source limits](zun/TH04_ZUN_MIXED_COMPOSITE_V788.md)
- [DIET MZ partition and packing limits](packed/TH04_DIET145F_MZ_PARTITION_V231.md)

## Evidence catalog

The links below route to historical proofs and experiments. Their per-packet
counts, file paths, and proposals do not supersede the current ledgers.

### Cross-artifact semantic contracts

- [Shared process-local LCG and resident seed lifecycle](product/TH04_SHARED_RANDOM_LCG_SEMANTICS_V1246.md)

### MAIN.EXE

- [Item drop, collection, motion and scoring semantics](main/TH04_MAIN_ITEM_SEMANTICS_V1248.md)
- [Checkerboard counted-LOOP blocker](main/TH04_MAIN_CHECKERBOARD_V396.md)
- [Stage 4 carpet low-level producer blocker](main/TH04_MAIN_KURUMI_CARPET_V174.md)
- [snd_load DS/MOV analysis (historical; superseded by v836)](main/TH04_SND_LOAD_DS_V391.md)
- [Cross-cutting compiler/FIXUPP negatives (historical routing)](main/TH04_MAIN_FIXUP_CODEGEN_PROBES.md)
- [Public trial provenance intake](main/TH04_TRIAL_PROVENANCE_V500.md)

### OP / MAINE / packed artifacts

- [Shared CDG loader source and complete module replay across MAIN, OP, and MAINE](op-maine/TH04_SHARED_CDG_LOAD_V797.md)
- [Shared CDG renderer source and complete module replay across MAIN, OP, and MAINE](op-maine/TH04_SHARED_CDG_PUT_V799.md)
- [Shared PC-98 input sensing source across MAIN, OP, and MAINE](op-maine/TH04_SHARED_INPUT_V802.md)
- [Shared BGIMAGE rectangle ASM module in OP and MAINE](op-maine/TH04_SHARED_BGIMAGER_V805.md)
- [OP CDG alpha-only renderer reviewed boundary and cold module replay](op-maine/TH04_OP_CDG_NOCOLORS_V806.md)
- [OP CDG no-alpha renderer shared source and cold module replay](op-maine/TH04_OP_CDG_NOALPHA_V807.md)
- [OP horizontal-flip lookup generator boundary and shared source replay](op-maine/TH04_OP_HFLIP_LUT_V808.md)
- [OP font-effects renderer code/data and internal boundaries](op-maine/TH04_OP_GRAPH_PUTSA_FX_V809.md)
- [MAINE CDG plane renderer complete source module](op-maine/TH04_MAINE_CDG_PLANE_V814.md)
- [OP/MAINE/ZUN decoded-function acceptance plane](packed/TH04_DECODED_FUNCTION_ACCEPTANCE_V508.md)
- [Three-artifact cold function smoke and acceptance limits](packed/TH04_THREE_ARTIFACT_SMOKE_V509.md)
- [OP/MAINE shared frame-delay decoded acceptance](packed/TH04_SHARED_FRAME_DELAY_V510.md)
- [OP/MAINE shared PI decoded acceptance](packed/TH04_SHARED_PI_V511.md)
- [OP/MAINE shared PMD resident decoded acceptance](packed/TH04_SHARED_PMD_V512.md)
- [OP/MAINE shared MMD resident decoded acceptance](packed/TH04_SHARED_MMD_V513.md)
- [OP/MAINE shared KAJA interrupt decoded acceptance](packed/TH04_SHARED_KAJA_V514.md)
- [OP/MAINE shared sound-mode decoded acceptance](packed/TH04_SHARED_MODE_V515.md)
- [OP/MAINE shared delay-until-measure decoded acceptance](packed/TH04_SHARED_DELAY_V516.md)
- [OP/MAINE shared input-wait decoded acceptance and compact replay snapshots](packed/TH04_SHARED_INPUT_WAIT_V565.md)
- [OP/MAINE shared polar / vector2_at decoded acceptance](op-maine/TH04_SHARED_VECTOR_MATH_V570.md)
- [MAINE 50-byte cutscene helper boundary at payload 0xA815](op-maine/TH04_MAINE_BOX_ANIMATE_BOUNDARY_V572.md)
- [MAINE indirect-dispatch function boundary at payload 0xA847](op-maine/TH04_MAINE_SCRIPT_OP_BOUNDARY_V571.md)
- [MAINE script dispatcher natural-C++ exact replay](op-maine/TH04_MAINE_SCRIPT_OP_EXACT_V685.md)
- [MAINE cutscene animation natural-C++ exact replay](op-maine/TH04_MAINE_CUTSCENE_ANIMATE_EXACT_V687.md)
- [MAINE sound-effect function boundaries](op-maine/TH04_MAINE_SND_SE_BOUNDARIES_V699.md)
- [MAINE staff background expansion helper natural-C++ exact replay](op-maine/TH04_MAINE_STAFF_BG_HELPER_EXACT_V700.md)
- [MAINE staffroll animation exact replay](op-maine/TH04_MAINE_STAFFROLL_ANIMATE_EXACT_V702.md)
- [MAINE skill percentage exact replay](op-maine/TH04_MAINE_SKILL_PERCENTAGE_EXACT_V706.md)
- [MAINE million-fraction renderer exact replay](op-maine/TH04_MAINE_MILLION_FRACTION_EXACT_V708.md)
- [MAINE sub_B81D exact replay](op-maine/TH04_MAINE_SUB_B81D_EXACT_V711.md)
- [MAINE sub_B9F2 physical ownership and exact replay](op-maine/TH04_MAINE_SUB_B9F2_EXACT_V714.md)
- [MAINE verdict owner exact replay and BB81 boundary correction](op-maine/TH04_MAINE_VERDICT_OWNER_EXACT_V717.md)
- [MAINE SCORE tail boundary/source-admissibility review](op-maine/TH04_MAINE_SCORE_TAIL_SOURCE_REVIEW_V720.md)
- [MAINE strict-source frontier after v730-v732](op-maine/TH04_MAINE_STRICT_FRONTIER_V732.md)
- [MAINE SND_LOAD artifact-local hybrid closure](op-maine/TH04_MAINE_SND_LOAD_HYBRID_V829.md)
- [MAINE shared-sound artifact-local closure](op-maine/TH04_MAINE_SND_SE_CROSSGAME_V830.md)
- [MAINE regist_menu compiler frontier (historical; superseded by v835)](op-maine/TH04_MAINE_REGIST_FRONTIER_V831.md)
- [MAINE SCORE codec artifact-local hybrid closure](op-maine/TH04_MAINE_SCORE_CODECS_HYBRID_V832.md)
- [MAINE cutscene EGC artifact-local hybrid closure (historical checkpoint)](op-maine/TH04_MAINE_CUTSCENE_EGC_HYBRID_V833.md)
- [MAINE SCORE EGC helper closure](op-maine/TH04_MAINE_SCORE_EGC_HYBRID_V834.md)
- [MAINE regist_menu ordinary-C++ closure](op-maine/TH04_MAINE_REGIST_TERNARY_V835.md)
- [TC4.02 SCORE rotate-intrinsic negative surface](op-maine/TH04_SCORE_ROTATE_INTRINSICS_V760.md)
- [BGIMAGE hybrid producer / relocation closure](op-maine/TH04_BGIMAGE_HYBRID_V489.md)
- [OP big menu/title exact replay](op-maine/TH04_OP_BIG_MENU_TITLE_EXACT_V735.md)
- [OP main-menu producer boundary correction and exact replay](op-maine/TH04_OP_MAIN_REMAINING_EXACT_V742.md)
- [OP setup submenu exact replay](op-maine/TH04_OP_SETUP_SUBMENUS_EXACT_V745.md)
- [OP Music Room remaining exact replay](op-maine/TH04_OP_MUSIC_REMAINING_EXACT_V748.md)
- [OP ZUNSOFT current natural-C++ owner exact replay](op-maine/TH04_OP_ZUNSOFT_NATURAL_EXACT_V753.md)
- [OP SCORE codec cross-game hybrid closure](op-maine/TH04_OP_SCORE_CODECS_HYBRID_V821.md)
- [OP shared-sound producer provenance bound (superseded by v827)](op-maine/TH04_OP_SND_SE_SHARED_V822.md)
- [OP shared-sound cross-game hybrid closure](op-maine/TH04_OP_SND_SE_CROSSGAME_V827.md)
- [OP internal EGC-start hybrid closure](op-maine/TH04_OP_EGC_START_HYBRID_V824.md)
- [OP EGC rectangle-copy hybrid closure](op-maine/TH04_OP_EGC_COPY_HYBRID_V825.md)
- [OP nopoly_B_put cross-game hybrid closure](op-maine/TH04_OP_NOPOLY_HYBRID_V826.md)
- [OP SND_LOAD complete-producer provenance bound (superseded by v828)](op-maine/TH04_OP_SND_LOAD_PROVENANCE_V823.md)
- [OP SND_LOAD maintained-hybrid closure](op-maine/TH04_OP_SND_LOAD_HYBRID_V828.md)
- [OP strict natural-source frontier](op-maine/TH04_OP_STRICT_FRONTIER_V766.md)
- [OP egcrect physical-boundary closure](op-maine/TH04_OP_EGCRECT_BOUNDARIES_V757.md)
- [OP op_main.cpp remaining functions exact replay](op-maine/TH04_OP_MAIN_REMAINING_EXACT_V742.md)
- [OP remaining m_char.cpp exact replay](op-maine/TH04_OP_MCHAR_REMAINING_EXACT_V738.md)
- [OP historical SCORE_TEXT producer](op-maine/TH04_OP_SCORE_GROUP_V488.md)
- [OP/MAINE score codec boundary / provenance review](op-maine/TH04_SCORE_CODEC_BOUNDARIES_V540.md)
- [OP/MAINE SCORE high-score boundary / provenance review](op-maine/TH04_SCORE_HISCORE_BOUNDARIES_V541.md)
- [OP hi_view boundary correction, provenance, and accepted stage renderer](op-maine/TH04_OP_HI_VIEW_BOUNDARIES_V542.md)
- [MAINE SCORE natural C++ and decoded acceptance](op-maine/TH04_MAINE_SCORE_CPP_V479.md#v543-maintained-score-insertion-acceptance)
- [DIET MZ partition / derived minalloc](packed/TH04_DIET145F_MZ_PARTITION_V231.md)
- [Packed BGM-BSS file-backing mechanism](packed/TH04_BGM_BSS_FILEBACK_V492.md)
- [ZUN-modified MASTER provenance](packed/TH04_ZUN_MASTER_VERSION_V493.md)
- [BGM BSS Reduction #172 provenance](packed/TH04_BGM_BSS_REDUCTION172_V494.md)

### ZUN.COM

- [ZUN launcher selector symbolic source and boundary](zun/TH04_ZUN_SELECTOR_V786.md)
- [ZUN launcher mover and customization tail sources](zun/TH04_ZUN_LAUNCHER_TAILS_V787.md)
- [ZUN generated directory and mixed-input flat build](zun/TH04_ZUN_MIXED_COMPOSITE_V788.md)
- [ZUN resident main](zun/TH04_ZUN_MAIN_V241.md)
- [ZUN standalone component link](zun/TH04_ZUN_COMPONENT_LINK_V317.md)
- [ZUNINIT physical boundary review](zun/TH04_ZUNINIT_BOUNDARIES_V520.md)
- [ZUNINIT Shift-JIS converter semantic Oracle](zun/TH04_ZUNINIT_SJIS_V777.md)
- [ZUNINIT text VRAM writer runtime Oracle](zun/TH04_ZUNINIT_TEXT_VRAM_V778.md)
- [ZUNINIT text support symbolic ASM owner](zun/TH04_ZUNINIT_TEXT_SUPPORT_ASM_V779.md)
- [ZUNINIT complete symbolic component cold link](zun/TH04_ZUNINIT_SYMBOLIC_COMPONENT_V785.md)
- [MEMCHK physical boundary review](zun/TH04_MEMCHK_BOUNDARIES_V521.md)
- [ZUN MEMCHK DOS_PUTS2 source-owner correction](zun/TH04_ZUN_MEMCHK_DOS_PUTS2_OWNER_V769.md)
- [ZUN MEMCHK natural source ownership and first authored exact function](zun/TH04_ZUN_MEMCHK_NATURAL_EXACT_V773.md)
- [ZUNINIT/MEMCHK generated-assembly provenance](zun/TH04_ZUN_GENERATED_ASM_PROVENANCE_V522.md)
- [ZUN DOS_FREE library replacement](zun/TH04_ZUN_DOS_FREE_V524.md)
- [ZUN DOS_AXDX library replacement](zun/TH04_ZUN_DOS_AXDX_V525.md)
- [ZUN DOS_PUTS2 library replacement](zun/TH04_ZUN_DOS_PUTS2_V526.md)
- [ZUN FILE_CREATE library replacement](zun/TH04_ZUN_FILE_CREATE_V527.md)
- [ZUN FILE_ROPEN library replacement](zun/TH04_ZUN_FILE_ROPEN_V528.md)
- [ZUN FILE_WRITE library replacement](zun/TH04_ZUN_FILE_WRITE_V529.md)
- [ZUN FILE_SEEK / FILE_TELL library replacement](zun/TH04_ZUN_FILE_SEEK_V530.md)
- [ZUN FILE_APPEND library replacement](zun/TH04_ZUN_FILE_APPEND_V531.md)
- [ZUN FILE_FLUSH / FILE_CLOSE library replacement](zun/TH04_ZUN_FILE_CLOSE_V532.md)
- [ZUN DOS_ROPEN / FONTFILE_OPEN library replacement](zun/TH04_ZUN_FONTOPEN_V533.md)
- [ZUN VERSION / GRP pure-data library replacement](zun/TH04_ZUN_VERSION_GRP_V534.md)
- [ZUN FIL file-state DATA / BSS library replacement](zun/TH04_ZUN_FILE_STATE_V535.md)
- [ZUN compact local MASTER archive](zun/TH04_ZUN_COMPACT_MASTER_V536.md)
- [ZUN Borland runtime inventory / EMU-MATHS removal](zun/TH04_ZUN_RUNTIME_INVENTORY_V537.md)
- [ZUN resident six-byte layout cascade diagnostic](zun/TH04_ZUN_RESIDENT_SHIFT_V546.md)
## Recent MAIN milestones

- [Accepted MAIN cohort and durable exact summary](main/TH04_MAIN_EXACT_BATCH.md)
- [Dialog ownership / relocation history](main/TH04_MAIN_DIALOG_BOUNDARY_V180.md)
- [Dialog render producer evidence](main/TH04_MAIN_DIALOG_RENDER_V182.md)
- [Thick-laser producer](main/TH04_MAIN_THICKLASER_UPDATE_V181.md)
- [Player-shot lifecycle and damage semantics](main/TH04_MAIN_SHOTS_SEMANTIC_V1239.md)
- [Gather-point renderer](main/TH04_MAIN_GATHER_POINT_RENDER_V326.md)
- [Native MAIN EMS-stage startup differential](product/TH04_NATIVE_MAIN_EMS_STARTUP_V1080.md)

Resolved one-off packet notes are folded into the exact summary, CSV ledgers,
and Git history instead of remaining in the routine documentation surface.

## Directory map

| Directory | Scope |
| --- | --- |
| [`main/`](main/) | MAIN code, layout, compiler, and boundary evidence |
| [`op-maine/`](op-maine/) | OP/MAINE source shared by those artifacts |
| [`packed/`](packed/) | DIET container, payload, header, and relocation work |
| [`shared/`](shared/) | Evidence for code or declarations shared across artifacts |
| [`zun/`](zun/) | ZUN.COM resident, configuration, and support code |

Version suffixes remain in filenames so old evidence and Git history stay
addressable. Treat every versioned note as state-at-that-packet. Continue an
existing subject note when an experiment advances the same claim. Add a new
note only for a distinct ownership decision, reusable negative result, or
replay boundary. Keep live priorities in
[`RE_HANDOFF.md`](../RE_HANDOFF.md) and live counts in the CSV ledgers and
generated progress reports. Notes outside current open questions are retained
evidence; do not scan them during routine handoff.

VSync and ordinary-text notes include the joined v1412 native producer and
full GNU/UBSan, original corpus, default-route and retention checks.

The VSync note includes the v1416 joined MAINE wait producer, both complete
compiler graphs, independent original controls and retained parent evidence.

The VSync note routes the v1417 live delay/bulk counter owner and preserved
parent source, original cases, full compiler graphs and recovery.

The VSync note routes v1423 actual elapsed MAINE consumers and phase handoff,
original controls, whole-route pages/current DAC projection and owned archives.

The VSync note routes v1424 Staff elapsed waits and inherited Count1,
original time/request and actual-page controls, failures and archive restore.

The VSync note routes v1425 Cutscene elapsed requests and high-byte Escape projection,
original time/request and actual-page controls, failures and archive restore.

The VSync note routes v1426 MAIN good/bad/Extra elapsed fade16 and same-admission input,
original time/request and actual-page controls, failures and archive restore.

The VSync note routes v1427 whole Game Over elapsed counters/input,
Continue/Quit real saves and complete displays, failures and archive recovery.

The VSync note routes v1428 elapsed registration/all callers, original loops/files,
failed writer freeze, unresolved short-input graphics and verified archive recovery.

The VSync note routes v1429 registration signed numeral requests and WORD slots,
exhaustive original controls, actual drawings and unowned-memory limits.

The SUPER sprite note routes v1430 original byte/WORD passes, zero-count/wrap
controls, actual registration drawings and guarded Unicorn RETF recovery.

[Native MAIN pause](product/TH04_NATIVE_PAUSE_V1431.md) routes v1431 original
menu/input controls, actual pause/resume/Quit/second MAIN and Linux SDL keys.

[Native natural routes](product/TH04_NATIVE_NATURAL_ROUTES_V1432.md) routes v1432 strict clear
gates and four current GNU/UBSan natural routes with unchanged C++ producers.
