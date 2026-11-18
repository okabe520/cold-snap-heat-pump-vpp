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
