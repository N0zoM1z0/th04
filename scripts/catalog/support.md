# Imported libraries, fixtures and tool-side support

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [boundary_review/__init__.py](../boundary_review/__init__.py) | support | Tracked TH04 multi-artifact boundary-review tools. |
| [ghidra/ExportFunctionInventory.java](../ghidra/ExportFunctionInventory.java) | tool-script | Export a read-only Ghidra function inventory for physical boundary review. |
| [ghidra/ExportMzAttestation.java](../ghidra/ExportMzAttestation.java) | tool-script | Export loaded MZ bytes/mappings for independent database attestation. |
| [ghidra/SeedCodeEntries.java](../ghidra/SeedCodeEntries.java) | tool-script | Seed the DOS entry before headless auto-analysis; this is an analysis aid. |
| [lib/__init__.py](../lib/__init__.py) | support | Shared helpers for TH04 reconstruction tooling. |
| [lib/analysis.py](../lib/analysis.py) | support | Pinned analysis-tool identities and private Ghidra path policy. |
| [lib/dos_short_tree.py](../lib/dos_short_tree.py) | support | Stage a C/C++ source and its include closure under DOS 8.3 names for the PC-98 IDE compiler. |
| [lib/ghidra.py](../lib/ghidra.py) | support | Independent validation of private Ghidra MZ attestation exports. |
| [lib/link_model.py](../lib/link_model.py) | support | Check linked DOS images against the symbolic references of their OMF inputs. |
| [lib/omf.py](../lib/omf.py) | support | Strict, dependency-free Intel OMF record validation. |
| [lib/omf_link.py](../lib/omf_link.py) | support | Read the link-relevant parts of OMF objects and libraries. |
| [lib/pc98.py](../lib/pc98.py) | support | Small, dependency-free PC-98 target and DOS MZ helpers. |
| [lib/product_link.py](../lib/product_link.py) | support | Choose a DOS product's link objects; master.lib modules link only when referenced, like library members. |
| [lib/reconstruction.py](../lib/reconstruction.py) | support | Shared strict and diagnostic views for reconstruction candidates. |
| [lib/targets.py](../lib/targets.py) | support | Read hash-pinned private target artifacts without weakening provenance checks. |
| [lib/th04_sprites.py](../lib/th04_sprites.py) | support | Generate the four TH04 MAIN sprite owners for a bounded link diagnostic. |
| [lib/toolchain.py](../lib/toolchain.py) | support | Deterministic identities for private toolchain files and directory trees. |
| [runtime/verify_dos_palette_show.py](../runtime/verify_dos_palette_show.py) | command | Compare original and rebuilt palette_show port transcripts, including LCD. |
| [runtime/verify_dos_text_character.py](../runtime/verify_dos_text_character.py) | command | Compare linked ordinary text writers with retained original MAIN execution. |
