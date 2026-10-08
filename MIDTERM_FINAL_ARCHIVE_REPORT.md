# Final Midterm Optimization Archive

Final archive date: 2026-10-08 (America/Chicago). Independent numerical validation was completed on 2026-10-07; lossless-storage and publication checks continued on 2026-10-08.

Preserved Git parent: `69e5470f8f830df84b896858eb7614791b65d8c7`.

Repository: https://github.com/okabe520/cold-snap-heat-pump-mpc

Visibility: PRIVATE. Branch: main. Final immutable reference: `midterm-final^{commit}`. The commit is resolved by `git rev-parse midterm-final^{commit}` after fetching the tag; this report cannot contain its own enclosing commit hash without changing that hash. The delivery receipt records the exact final SHA. Existing history is preserved; no force push, collaborator changes or license addition.

## Contents

The archive includes the original Rolling MPC / Dummy model / Fixed / Simple freeze and tests; the 96/96 candidate optimality and unified-objective fairness audit with Event-Aligned analysis; frozen-weather audit; H0 reference and H3/H4/H5/H7/H8/H9 cold-minimum alignment sweep; H3/H4/H5 comfort-matched timing-value test; background-load provenance audit; and all 12 PPT figures in PNG/SVG with source map, index and portable plotting script.

Runtime, configuration and original numerical inputs remain unchanged. All supplemental numerical CSVs, raw source snapshots and forecast plans are retained byte for byte. Documentation links and reproduction/plotting IO paths are adapted for independent operation. Duplicate historical workspaces, environments and caches are excluded. The early `MIDTERM_FREEZE_SHA256.json` is historical; `FINAL_ARCHIVE_SHA256.json` inventories the final payload.

Storage exception: NOAA CSV is retained in a lossless gzip wrapper; decompression exactly restores the original 6,636,344 bytes and source SHA256. The portable reader and privacy checker read the compressed snapshot directly; that IO adaptation was separately reverified in the independent environment. The original retrieval manifest is unchanged, with an explicit archive-storage mapping added.

## Validation

Validation runs in a separate clean archive copy and isolated Python 3.12.14 virtual environment, with system site packages disabled and PYTHONPATH cleared. The pinned NumPy 2.5.3, SciPy 1.18.1 and Matplotlib 3.11.2 distributions and their dependencies are copied into that environment; no development code or external Work results are on its import path. Fresh package installation from PyPI was not tested; the offline isolated installed-distribution environment was tested. Dependencies are specified in requirements.txt.

Commands: `python -m unittest discover -s tests -v`; `python scripts/reproduce_research.py all`; `python scripts/build_midterm_figure_pack.py`; `python scripts/validate_archive.py`.

Core tests verify import, baseline, MPC execution, interface contracts, state isolation, frozen fixtures and complete original regression. Supplemental checks replay all saved H0 plans and candidates, solve the 96 shortened-horizon cycles and 16 probes, reproduce Old Finite, execute all 21 timing-sweep strategy cases, reproduce all 177 comfort-search candidates and 756 matched-test records, and verify all 336 weather/background rows against raw EIA/NOAA data. Absolute numerical tolerance is 1e-6, with tighter analytic-source checks. Hash checks verify authoritative numerical files remain unchanged.

The figure check regenerates all 12 images, verifies eight MAIN/four BACKUP PNG/SVG pairs, compares PNG pixels against the frozen presentation pack, parses SVGs, and checks local Markdown references. Privacy review checks repository file inventory, private-key/token patterns, absolute personal paths and excluded environment/cache categories. Public DEMO_KEY references are documented source placeholders, not private credentials. Region is verified from cached ISNE records; privacy does not mean scientific assumptions are resolved.

Final test evidence is in [FINAL_ARCHIVE_VERIFICATION.json](verification/FINAL_ARCHIVE_VERIFICATION.json).

Validation outcome: **Clean run PASS; numerical consistency PASS; figure completeness PASS; privacy PASS.** All seven core tests and every supplemental reproduction passed. Maximum supplemental numerical difference: 3.552713678800501e-15. All 12 regenerated presentation PNGs match the frozen pixels. No formal experiment is missing a working offline reproduction path.

## Limitations and Unresolved Assumptions

- H0 is the separate early reference, not a member of the new common cold-minimum sweep baseline. H5 is the main presentation scenario.
- Current physics remains Dummy; full real House/HVAC surrogate integration has not been validated.
- The controller targets its household peak plus comfort, not ISO-NE system peak; aggregate results are residential portfolio proxies only.
- EIA UTC hour-ending and NOAA local-standard timestamp semantics are adopted assumptions whose independent official verification remains unresolved. Internal conversion and common-timeline consistency pass.
- Background uses total ISNE demand shape and 2020 RECS New England January amplitude. The 2026 transfer, regional mapping and non-heating shape are approximations.
- RMS comfort matching gives preliminary evidence in H3/H4/H5 only; maximum/end temperature and individual trajectories are not matched, and no causal forecast-ablation evidence is available.
- Historical source-fetch/preparation scripts are retained for lineage only. Current experiments and the PPT pack reproduce offline from supplied inputs; pixel identity of legacy report illustrations is not a release gate.

No new experiments, control modifications, parameter changes or surrogate integration are included. Stop after tagging the validated archive.
