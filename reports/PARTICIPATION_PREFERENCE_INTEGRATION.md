# Personalized participation preference integration

Local research branch: `research/individual-comfort-preferences`.
Accepted main remains `76383530536c99ef2764a19f1ca60def818ca8fb`.
Local preview: http://127.0.0.1:8782/

## Scope

One animated, accessible three-segment control follows the existing temperature inputs. Its only text is Your Priority, Comfort First, Balanced and Rewards First. Balanced is the initial default. Existing layout, palette, typography, customer steps, result components and chart styles are retained. The control supports click, arrows, Home/End, visible keyboard focus, disabled states and reduced motion.

`platform/participation.py` loads the exact saved S1 assignment, then optionally overrides H001 only. The research objective substitution reuses all original `VPPProblem` constraints. The production optimization, physical models and compensation parameters are unchanged. Household reporting now uses each household's actual weight.

The frozen baseline is read directly when only hard bounds or priorities change. A changed normal temperature invokes the existing baseline equations, initial-state update, feedforward update and background accounting. A cache keyed by selected household, normal temperature and frozen physical inputs allows subsequent priority changes at that same normal temperature to reuse the baseline. Caches and run outputs stay in ignored F-drive work directories.

No predetermined reward values are used in optimization requests. Five validated full-model research fixtures are restored with explicit source paths: the three S1 H001 priority choices and the two narrow-bound cases. They retain their own solved trajectories, economics and duals. Any new request runs the full 180-home CLARABEL model. A real browser-originated request is recorded below.

## Analytics

The active scenario supplies all overview and household metrics. Household records include actual participation preference, multiplier and effective weight. Model uses a standard rendered household-weighted objective. Shadow Prices reads each new result's own dual arrays and analytical KKT residuals, not another case's sensitivities. Existing uniform V3 snapshots retain their original behavior; old finite-difference experiments are not presented as new-run tests.

## Focused validation

- Six original customer-input tests pass.
- Six new integration tests pass, including exact population loading, single-household override, unchanged other 179 weights, exact frozen-baseline reuse, reuse after a personalized normal-temperature change, baseline recomputation, objective identity, actual solver-derived outcomes, narrow-bound collapse, per-household weighted-cost aggregation and active dual ownership/JSON serialization.
- Python syntax and changed frontend JavaScript syntax checks pass.
- Local HTTP health, catalog, home, scenario, Shadow Prices and static assets return 200.
- Export contains input snapshots, actual results and dual arrays; invalid priority receives 400.
- The three original physical archetypes and every operating constraint remain intact. No research campaign is rerun.

## Browser review and artifacts

Screenshots are in `platform/screenshots/participation/`. `selector-preview.html` is a standalone animated preview using the exact control styles; it is not an added app route or an extra customer step. No microcopy, tooltip, weight badge or explanatory caption is added to the selector.

Browser-originated live solve `run_ffc48a48d3a6`: optimal; H001 Rewards First reduction 2.175391684 kWh, DR compensation $7.220793137, bill savings $0.663494464, total benefit $7.884287600. Every frozen baseline array is byte-value identical, all original validation checks pass and aggregate excess is below tolerance. Actual-run KKT stationarity residual is 1.13e-09. Browser clicks and keyboard ArrowRight/End both change the selected priority; technical navigation and the household-weighted KaTeX objective render correctly. Five requested screenshots are saved, with screenshot-only temporary C-drive transit immediately moved to F under the user's earlier authorization.

No GitHub access, upload, remote branch, merge or deployment is performed.
