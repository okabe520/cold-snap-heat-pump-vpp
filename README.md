# Cold-Snap Heat Pump MPC — Final Midterm Archive

A self-contained, offline optimization demonstrator and frozen midterm research archive. The repository remains **private**. The final archive is identified by `midterm-final`. All current experiments use a Dummy thermal model; this validates a framework, not a real house or the ISO-NE power system.

## 1. Research Motivation

Cold weather can concentrate residential heating demand. This project investigates whether autonomous local heat-pump control can use thermal flexibility to reduce household heating peaks while preserving comfort. Regional portfolio calculations are a separate, passive evaluation layer.

## 2. Research Questions

- Can a rolling local controller outperform a specified feasible constant-setback candidate on its own objective?
- How does alignment of the control window with a real cold minimum affect performance?
- Does a timing advantage remain when population RMS comfort is approximately matched?
- What can—and cannot—be inferred from the weather and background-load proxies?

## 3. Optimization Framework

Four equally weighted simplified house archetypes have independent plant and prediction instances. Each controller observes its own state and a 6 h outdoor-temperature forecast, solves every 15 min and executes only its first heating-setpoint action. The frozen SLSQP objective is

`J_i,k = 0.4 z_i,k / P_ref,i + 0.6 mean[(Tin_i,end − 21°C)² / (1°C)²]`.

The epigraph bounds total household heating electrical power. Each horizon contains 24 intervals; indoor temperatures must remain within 20–22°C and heating setpoints within 19–23°C. HVAC availability is fixed on, cooling setpoint is fixed at 26°C and initial temperature is 21°C. There is no energy, terminal or ramp penalty. `P_ref` remains the original H0 Fixed reference throughout. Optimizer and physics in `runtime/` are unchanged from the earlier archive.

Fixed holds 21°C. Original Simple holds 20.515°C. Comfort-matched Simple uses the frozen constants below. Portfolio powers are population-average kW/house, not whole-region MW.

## 4. Local Information Boundary

The controller minimizes **its own household normalized peak plus comfort**, not ISO-NE system peak. It does not receive aggregate demand, other houses' states, background load, price or ISO system-peak timing. Aggregation and background addition occur after local decisions. Current Dummy physics uses **outdoor temperature only**; wind, solar irradiance and humidity are not current optimizer inputs.

## 5. Experimental Design

**H0 is the original reference and regression case:** Jan 25, 2026, 12:00–18:00 EST, with a forecast tape through 24:00. It begins during recovery from cold conditions. It must not be compared with H3–H9 as if generated from the same sweep baseline.

**H3/H4/H5/H7/H8/H9** shift a fixed 6 h window along the same real overnight weather and background-load timeline. The frozen 15 min cold minimum occurs Jan 25 at 03:45 EST; the case number gives its relative position in hours. Weather is neither mirrored, rescaled nor synthesized. Each case has 48 controller inputs, identical house initialization and unchanged optimizer parameters.

**Optimality/fairness audit:** 96 saved H0 rolling plans are replayed against feasible constant-Simple candidates at the same states and forecasts. A diagnostic Event-Aligned counterfactual shrinks the horizon to the fixed 18:00 evaluation end; it is not a principal controller. Sixteen same-state probes and an Old Finite pure-peak reference are retained.

**Comfort-matched test:** in H3/H4/H5, a coarse scan followed by a 0.001°C grid selects constant Simple solely by absolute RMS comfort error, then lower setback. Peak, objective and energy do not determine selection. The comparison reuses frozen Rolling trajectories without retuning MPC.

## 6. Midterm Results

- All 96 H0 rolling plans beat the specified feasible Simple candidate on their local planned objective. This is **candidate dominance**, not proof of global optimality.
- H0 realized population objective is 0.471299760 for Rolling versus 0.472789629 for Simple, while portfolio peak is slightly higher: 3.850996209 versus 3.837537873 kW/house. These are distinct evaluation measures.
- The original constant-Simple timing sweep changes sign across alignments. Different comfort service levels prevent interpreting peak differences as isolated forecast value.
- Comfort-matched results provide **preliminary support for timing value** in three selected cases:

| Case | Matched Simple setpoint | Rolling − Simple portfolio peak (kW/house) | RMS matching error (°C) |
|---|---:|---:|---:|
| H3 | 20.9065°C | −0.103556498 | −0.000056881 |
| H4 | 20.9335°C | −0.116437734 | −0.000128195 |
| H5 | 20.9455°C | −0.123866122 | −0.000214786 |

H5 is the main presentation example; H0 weather and reference results are backup. The [12-figure PPT pack](figures/FIGURE_INDEX.md) has 8 main and 4 backup figures, each in PNG and SVG, with a [source map](figures/SOURCE_MAP.md).

## 7. Model and Data Limitations

The model remains **Dummy/simplified physics**. Matching plant and prediction models make this an optimistic integration test. A complete real House/HVAC surrogate has **not** passed MPC integration validation. Results do not establish whole ISO-NE system peak reduction.

Background is an **ISNE demand-shaped, RECS-scaled residential proxy**. Cached EIA records explicitly identify ISNE / ISO New England / Demand. Hourly MWh over 1 h are interpreted as average MW. The amplitude is

`S = (3.7 − 0.8) × 10^9 kWh / (5.88 × 10^6 occupied housing units × 744 h) = 0.6628995684295225 kW/house`.

`P_background(q) = L_hour(q) / 18212.125 MW × S`.

The numerator and housing count are 2020 RECS New England January values, released May 2025. EIA total demand supplies shape, not residential-only or heating-subtracted load. The 2020-to-2026 transfer, Census-division mapping and Boston Logan regional-weather representation are assumptions. Code assumes EIA UTC hour-ending and NOAA local-standard time; official timestamp semantics were not independently captured, so true absolute alignment remains **unresolved beyond internal code consistency**. See the [provenance audit](research/BACKGROUND_LOAD_PROVENANCE_AUDIT.md).

Comfort matching covers population RMS, not every house's trajectory, maximum deviation or end temperature. Three cases do not establish a general causal forecast advantage; no forecast-ablation experiment was performed.

## 8. Reproduction Instructions

Use Python 3.12 and pinned dependencies. After installation, all experiments and plots run **offline** using repository inputs. No API keys or Work files are required.

```text
python -m venv .venv
# Activate .venv using your platform's normal activation command.
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/reproduce_research.py all
python scripts/build_midterm_figure_pack.py
python scripts/validate_archive.py
```

The seven existing tests include the original `run_midterm_demo.py` regression; alternatively run that entry directly. It writes core `results/` and `verification/` in the checkout, so use a disposable clean checkout. Supplemental reproductions write only `.reproduction/`, preserving authoritative research CSVs. The plot script regenerates the 12 PPT figures from frozen results without model calls. SVG timestamps and documentation counts may differ; numerical data and rendered figures must agree.

Individual checks: replace `all` with `data`, `fairness`, `timing` or `comfort`. Timing reproduction solves only the seven existing cases, including H0, and may take several minutes. Core and supplemental result acceptance use absolute tolerance `1e-6`; analytic checks use tighter bounds where appropriate. Clean-copy evidence is in `verification/FINAL_ARCHIVE_VERIFICATION.json`.

`data/provenance_code/` preserves historical source-preparation lineage, not a current runnable downloader. The portable offline `data` check verifies raw EIA/NOAA values and final controller tapes. NOAA CSV is stored losslessly as `noaa_lcd_2026.csv.gz`; the reader verifies the original snapshot SHA256 after decompression. See [storage mapping](data/source_cache/ARCHIVE_STORAGE.json). RECS PDFs are included for inspection; published values and assumptions are documented in the audit. No sources are refetched.

## 9. Repository Structure

```text
runtime/                 Frozen model, contracts, controllers and evaluator
config/                  Frozen house and optimizer parameters
data/                    Final H0 inputs, saved forecasts, raw source cache,
                         historical finite reference and lineage code
results/                 Original H0 accepted results and regression fixture
research/                Final audits, timing sweep and matched test results
scripts/                 Offline reproduction, plotting and archive validation
figures/MAIN/            Eight main PPT figures, PNG + SVG
figures/BACKUP/          Four backup figures, PNG + SVG
tests/                   Original regression and boundary tests
verification/            Core and final archive validation evidence
docs/, templates/        Original interface documentation and templates
```

The earlier freeze is represented once; no duplicate `MIDTERM_OPTIMIZER_FREEZE/` tree is required. The final SHA256 manifest identifies payloads and copied numerical sources. Historical staging copies, Python environments, caches, credentials and temporary files are excluded.

## 10. Next Steps

Wait for an externally validated House/HVAC surrogate and independently establish its integration and state/output contracts. No surrogate, control redesign or new experiment is part of this archive.
