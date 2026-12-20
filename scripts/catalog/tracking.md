# Status, ledgers, CI and maintenance

See [usage](../README.md).

Categories route work; they do not claim current acceptance or successful replay.
Historical paths are retained. Read the source/subject note and use fresh outputs before executing.

| Path | Kind | Purpose |
| --- | --- | --- |
| [ci.py](../ci.py) | command | Fast checks over the whole tree: syntax, ledgers, build source paths, private files, whitespace; needs no private inputs. |
| [preflight.py](../preflight.py) | command | Run the fail-closed checks required before target-dependent work. |
| [progress.py](../progress.py) | command | Generate the conservative TH04 reconstruction progress snapshot. |
| [status.py](../status.py) | command | Derive reconstruction status from machine-readable ledgers. |
| [validate_tracking.py](../validate_tracking.py) | command | Fail closed on malformed reconstruction ledgers and exact claims. |
