# Final Midterm Source Provenance

The original freeze is represented by `runtime/`, `config/`, `data/frozen_inputs.json`, `results/`, tests and interface documentation. Supplemental formal outcomes are in `research/`; the PPT pack is in `figures/`. Numerical source files were copied byte for byte. Documentation received relative-link adaptations only; runtime and numerical configuration remain unchanged.

NOAA LCD, EIA ISNE and RECS snapshots appear once under `data/source_cache/raw/`, with the original source manifest. The EIA `DEMO_KEY` is a public placeholder, not a private credential. Historical preparation code is lineage evidence and is not required to reproduce experiments offline. H0 forecasts are in `data/h0_predictions/`; the Old Finite reference is in `data/old_finite/`.

NOAA's original CSV is stored in a lossless gzip wrapper, reducing 6,636,344 bytes to 481,956 bytes. Decompression yields the exact original SHA256. The retrieval manifest retains original names and hashes; `data/source_cache/ARCHIVE_STORAGE.json` maps the archive filename. This changes storage and reader IO only, not observations, interpolation, controller input values or experiment results.

`research/BACKGROUND_LOAD_PROVENANCE_AUDIT.md` documents scaling and unresolved timestamp assumptions. `scripts/reproduce_research.py data` checks cached observations against final frozen inputs without replacing them.

`FINAL_ARCHIVE_SHA256.json` inventories final payloads and copied numerical sources. `MIDTERM_FREEZE_SHA256.json` is the earlier historical archive checksum; subsequently adapted README/report bytes need not equal that earlier snapshot. Final validation independently checks unchanged runtime and all formal numerical files.
