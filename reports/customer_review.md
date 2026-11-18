# Customer platform review

Local preview: http://127.0.0.1:8768/

[Saved numerical checks](customer_review_results.json). Reproduce the three economic runs with scripts/run_emergency_checks.py.

## Economic checks

| Full-network run | Variable reward | Fixed reward | Total DR reward | Discomfort, °C²h | Reduction SD, kWh |
|---|---:|---:|---:|---:|---:|
| Main | $486.9974 | $180.00 | $666.9974 | 204.934480 | 0.122421 |
| Linear | $323.6556 | $180.00 | $503.6556 | 204.434544 | 0.171609 |
| Comfort ×2 | $487.6037 | $180.00 | $667.6037 | 204.605921 | 0.142748 |

Main fixed participation payment: $180.00. Variable compensation: $486.9974. Total VPP compensation expenditure: $666.9974. Average household DR compensation: $3.7055. Weighted comfort penalty: $276.2695. Optimization objective (variable reward + comfort): $763.2669.

All three runs use the full 180-household/network CLARABEL problem and pass physical, thermostat, comfort, terminal, 5% task, aggregate-cap, voltage and branch-capacity checks. The nonlinear schedule changes allocation relative to the linear comparison. Doubling gamma reduces temperature deviation.

## Personalized runs

| Home | Preferred, °F | Minimum, °F | Maximum, °F | Portfolio baseline, kWh | Task, kWh | DR reward | Bill savings | Total benefit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H001 | 70.0 | 65.0 | 72.5 | 4315.791637 | 215.789582 | $3.5383 | $0.3494 | $3.8877 |
| H001 | 68.9 | 66.2 | 72.5 | 4315.166596 | 215.758330 | $3.5377 | $0.3493 | $3.8870 |

Each personalized baseline satisfies the old-minus-replaced-plus-new energy identity. The other 179 power trajectories are unchanged. The physical parameter and bus checks pass. Each financial result is reconstructed independently from the saved power arrays. Export contains the actual inputs, preferences and outputs. Original V2 data, configuration and results have no changes.

## Browser checks

Home retrieval, invalid temperature ordering, actual solver submission, unit conversion, fresh results after preference edits, original analytic pages, scenario switching and network visualization were checked in the local browser. Export contents were verified through the local HTTP endpoint.

## Launch

Double-click platform/START_PLATFORM.bat, or run work/venv/Scripts/python.exe -X utf8 -B platform/launch.py from the repository root.

## Changed areas

- src/optimization.py and src/results.py: configurable c0, fixed reward reporting and household indoor bounds.
- platform/customer.py, server.py, bridge_worker.py and adapter.py: fixed home, asynchronous personalized requests and exports.
- platform/web/customer.js, customer.css, app.js and index.html: customer workflow, existing visual identity and Advanced Analytics.
- config/emergency_parameters.json and tests/test_customer_inputs.py: active local schedule and input checks.
- DATA_SOURCES.md, docs/DECISIONS.md, root/platform READMEs and launch files: provenance, implementation decisions and local startup.

The user approved GitHub publication on November 18, 2026, after the local frontend review.
