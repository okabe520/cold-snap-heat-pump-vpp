# VelaGrid VPP Studio

A local residential reward preview and the existing V2 research workspace, using one shared 180-household optimization engine.

## Launch

On this workstation, double-click [START_PLATFORM.bat](START_PLATFORM.bat), or run from the repository root:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B platform\launch.py
```

Open **http://127.0.0.1:8768/**. Set VELAGRID_PORT to choose another port. The launcher uses the project-local environment when present. On a new installation, install the root requirements into a local virtual environment with its package cache and temporary directories on the project drive.

## My Savings

1. Select **Auto-Detect My Home** to retrieve the same enrolled H001 record.
2. Set preferred, minimum and maximum indoor temperatures, in °F or °C.
3. Select **Optimize My Savings**. A complete 180-home/network solve usually takes several minutes.
4. View computed rewards, bill savings, heating power, thermostat commands and indoor temperature. Edit comfort inputs to run another preview with the same physical home.

The default equipment command range remains 64.4–72.5°F, separate from customer indoor bounds. Validation messages identify incompatible preferences. Changing an input hides the previous result until the new solve completes.

## Economics

The local winter schedule is in [emergency_parameters.json](../config/emergency_parameters.json): fixed participation $1, c0=$1.50/kWh, beta=$1.25/kWh² and gamma=$1.3480869982463206/(°C²h). At 1.2 kWh reduction, total DR reward is $3.70. Retail bill savings use $0.305/kWh and signed net reduction.

The solver minimizes variable compensation plus weighted discomfort. Fixed payments and retail savings are reported separately. Parameter sources and calibration are in [Data Sources](../DATA_SOURCES.md#9-winter-emergency-compensation).

## Advanced Analytics

The original Overview, Households, Network, Trade-offs and Model pages remain available. The scenario menu includes the local winter main result, saved V2 comparisons and new runs. The original nine-point V2 comparison grid retains its original economics; selected live results show their own actual rates and outputs. Temperature switching and result export remain available.

**Export** includes solved trajectories, the run's economic configuration, household inputs, heat pump inputs, feeder inputs and regenerated baseline. Customer exports also include the three submitted preferences.

## Research-grade analysis workflow

The platform is a working engineering interface, not a slide-only visualization. The original optimization model remains in `src/`; charts always use archived or newly solved trajectory data.

### Compare scenarios

Open **Advanced Analytics → Compare** to compare the accepted main, no-cap, linear-compensation and homogeneous-household scenarios. The page loads the original saved 180-home/24-interval API payloads, shows selectable aggregate power or cumulative energy trajectories, synchronizes the selected 15-minute interval with the household and feeder inspectors, and exports a machine-readable 24-row CSV comparison. Use the household and bus actions to open the same selected archived scenario in the existing full detail pages.

Comparison safeguards explain when the cases do not share identical baselines or compensation coefficients. A difference in payment contract should never be called an optimization efficiency gain.

### Shared operator time index

The **Overview**, **Households** and **Network** analytics pages share a persistent 24-step (15-minute) slider. Select a timestamp to highlight the portfolio and household trajectories or inspect voltages, line loading and home participation on the same time index. When switching pages the selected time persists. The comparison page has its own paired-case slider to avoid mixing selected scenario data.

### Engineering verification

Open **Advanced Analytics → Verification** after choosing a scenario. The checks combine reported solver-validation metadata with arithmetic recomputed from the selected scenario summary: target fulfillment, baseline/control/reduction identity, thermal model residuals, thermostat and air constraints, voltage/branch limits and aggregate power cap. The page includes model provenance, the archival solution method and links to sources, research decisions and the technical report. Verification of archived results is **not** a new solver run; use **Run again** for a fresh solve.

### Customer experience and engineering scope

**Load Sample Home** retrieves one fixed example H001. It does not discover a real address, utility enrollment or device telemetry. Editing that home's preferred/minimum/maximum temperature requests a new **full 180-home network optimization**, rather than returning a fabricated instantaneous payout.

The event is an offline deterministic scenario. The nominal network is a 33-bus reference feeder, not a surveyed New England feeder. The cap guarantees no *modeled event-period* portfolio excursion above baseline, not absence of rebound outside the six-hour horizon.

### Quality checks

- Choose `V2 · Main` in the scenario menu; compare it to `Without event power cap`. Confirm equal 215.770... kWh net reduction, and 43.9399... kW maximum no-cap above-baseline power.
- Move the comparison slider to 17:45, confirm the no-cap schedule exceeds its baseline and capped schedule does not.
- Move the shared operator timeline on Overview to 16:30, switch to Households and Network and confirm the selected time remains 16:30.
- Switch to the linear or homogeneous comparison and confirm explanatory caveats appear as appropriate.
- Inspect H001, then a feeder bus. Verify that the data matches the selected saved scenario, not a synthetic UI-only fixture.
- Open Verification for V2 Main and for the no-cap comparison: the cap check reports **off** for no-cap rather than incorrectly applying an inactive requirement.
- Export the comparison CSV and full selected-scenario ZIP. Confirm the CSV contains 24 intervals; ZIP contains the original trajectories and configuration.
- Edit the customer comfort input; confirm that older results disappear until a new full solve completes.
- Test at desktop and mobile widths. The existing UX remains available without entering the comparison page.

## Integration

| File | Role |
|---|---|
| customer.py | Fixed profile retrieval, input validation and personalized preparation through existing model functions |
| bridge_worker.py | Isolated full 180-home/network solve and independent residual validation |
| server.py | Loopback API, asynchronous jobs and export |
| adapter.py | Shared result serialization for customer and research views |
| web/customer.js and customer.css | Customer journey using existing components, variables and chart functions |
| ../src/optimization.py and results.py | Configurable c0, fixed-reward reporting and individual indoor bounds |

All new inputs, results, logs and caches are written under platform/work/. The original data/ and results/ stay unchanged. There is no duplicated optimization model or JavaScript dispatch model. The original research reproducer continues to use V2 defaults.

## Local review

The full revised main, linear-payment comparison and doubled-comfort-weight comparison are run by scripts/run_emergency_checks.py. The validation report is [customer_review.md](../reports/customer_review.md). Real browser captures are in [screenshots/customer-review](screenshots/customer-review).

GitHub publication was approved on November 18, 2026.
