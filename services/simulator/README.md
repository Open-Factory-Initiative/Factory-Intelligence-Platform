# Synthetic Factory Simulator

Generates deterministic simulator events for the Process Sentinel MVP.

The simulator is the first source in the local MVP path:

```text
Synthetic Factory Simulator
-> Ingestion Worker
-> Factory Event Store
-> Process Sentinel
```

Use it to create repeatable Factory Event JSONL files for local development,
tests, demos, and Process Sentinel workflows without connecting to real plant
systems.

## Available Scenarios

Current generated scenarios:

| Scenario | Purpose | Typical output path |
| --- | --- | --- |
| `normal` | Stable baseline operation with process and quality values inside limits. | `.local/events/normal.jsonl` |
| `gradual_drift` | Process signals gradually move away from baseline before a delayed quality concern. | `.local/events/gradual_drift.jsonl` |
| `sudden_excursion` | Short process excursion that creates an out-of-spec quality result. | `.local/events/sudden_excursion.jsonl` |
| `fill_weight_drift_demo` | Manufacturer-ready demo story: one product, one work order, one affected filler, baseline operation, gradual fill-weight drift, and delayed quality concern. | `.local/events/fill_weight_drift_demo.jsonl` |

The scenario type format also reserves `noisy_sensor` for a future simulator
scenario, but event generation for that scenario is not implemented yet.

## Run With Make

The recommended local entry point is `make simulate`, which sets the required
Python import path for this monorepo:

```bash
make simulate \
  SCENARIO=gradual_drift \
  SEED=42 \
  COUNT=24 \
  OUTPUT=.local/events/gradual_drift.jsonl
```

Useful variables:

- `SCENARIO`: `normal`, `gradual_drift`, `sudden_excursion`, or
  `fill_weight_drift_demo`. Defaults to `gradual_drift`.
- `SEED`: deterministic random seed. Defaults to `42`.
- `COUNT`: number of simulated samples. Defaults to `24`.
- `DURATION_MINUTES`: duration-style sample count. When set, it overrides `COUNT`.
- `OUTPUT`: JSONL output path. Defaults to `.local/events/$(SCENARIO).jsonl`.

Examples:

```bash
make simulate SCENARIO=normal OUTPUT=.local/events/normal.jsonl
make simulate SCENARIO=gradual_drift SEED=42 COUNT=24 OUTPUT=.local/events/gradual_drift.jsonl
make simulate SCENARIO=sudden_excursion SEED=7 DURATION_MINUTES=15 OUTPUT=.local/events/sudden_excursion.jsonl
make simulate SCENARIO=fill_weight_drift_demo SEED=120 COUNT=30 OUTPUT=.local/events/fill_weight_drift_demo.jsonl
```

## Direct CLI Usage

Direct module execution is available when `PYTHONPATH` includes the shared event
contracts and simulator service:

```bash
PYTHONPATH=packages/factory-events:services/simulator \
  .venv/bin/python -m factory_simulator.cli \
  --scenario gradual_drift \
  --seed 42 \
  --count 24 \
  --output .local/events/gradual_drift.jsonl
```

CLI options:

- `--scenario`: one of `normal`, `gradual_drift`, `sudden_excursion`, or
  `fill_weight_drift_demo`.
- `--output`: JSONL output path. Parent directories are created automatically.
- `--seed`: deterministic random seed. Defaults to `42`.
- `--count`: number of simulated samples to generate. Defaults to `24`.
- `--duration-minutes`: duration-style sample count; overrides `--count`.

The CLI prints a summary with the event count, output path, scenario, seed, and
effective count. Invalid scenario names are rejected before any output file is
written.

## Seeded Output

Use `SEED` through `make simulate` or `--seed` through the CLI to reproduce
simulator output exactly for tests, demos, and issue debugging:

```bash
make simulate SCENARIO=gradual_drift SEED=42 OUTPUT=.local/events/gradual_drift.jsonl
```

The same scenario, seed, count, and start time produce identical event payloads.
Changing the seed changes the generated noise while preserving valid Factory
Event payloads and the scenario's expected behavior.

## Output Format

Simulator output is newline-delimited JSON (`.jsonl`). Each line is one
serialized Factory Event envelope that validates against
`packages/factory-events`.

For each simulated sample, the generator emits:

- Two process measurement events: fill weight and filler nozzle pressure.
- One quality measurement event every third sample.

For example, `COUNT=24` writes 56 events: 48 process measurements and 8 quality
measurements.

Output directories are created automatically. The default local convention is
`.local/events/<scenario>.jsonl`.

## Manufacturer Demo Scenario

Use `fill_weight_drift_demo` for the polished Process Sentinel demo path. It is
designed to tell a clear manufacturer story:

- One site: `greenville_demo_site` / Greenville Demo Site
- One area: `packaging_area` / Packaging Area
- One line: `line_2` / Line 2
- One product: `ofi_demo_beverage` / OFI Demo Beverage
- One work order: `WO-DEMO-1007`
- One batch: `BATCH-DEMO-1007`
- One affected asset: `filler_f_201` / Filler F-201
- One quality check asset: `checkweigher_cw_201` / Checkweigher CW-201
- Process tags: `fill_weight` and `filler_nozzle_pressure`
- Baseline fill-weight behavior before drift starts
- Gradual fill-weight and nozzle-pressure drift
- Delayed quality concern after the process trend is visible

The recommended demo commands reset generated local state, generate deterministic
data, ingest it, and run Process Sentinel:

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
```

`make demo-reset` removes only generated demo files under `.local/`, which is
ignored by Git. It does not clean source files, production databases, or real
plant data.

Expected simulator output from `make demo-data`:

```text
wrote 70 events to .local/events/fill_weight_drift_demo.jsonl (scenario=fill_weight_drift_demo, seed=120, count=30)
```

The equivalent generic simulator command is:

```bash
make simulate \
  SCENARIO=fill_weight_drift_demo \
  SEED=120 \
  COUNT=30 \
  OUTPUT=.local/events/fill_weight_drift_demo.jsonl
```

Expected Process Sentinel output includes:

```text
sentinel complete: detections=1 evidence=2 recommendations=1
```

The expected demo detection lookup is:

```text
.local/storage/fill_weight_drift_demo_sentinel/detections.json
det_fill_weight_gradual_drift
```

## Dockerized OPC UA Demo Simulator

The local Docker Compose stack includes a small OPC UA demo simulator for the
manufacturer demo. It exposes normal-mode demo tags for one site, one line, one
filler asset, and one checkweigher asset. It is simulator-backed demo
infrastructure, not a production OPC UA connector.

Start only the OPC UA demo server:

```bash
docker compose -f infra/docker/docker-compose.yml up --build opcua-simulator
```

Endpoint from the host:

```text
opc.tcp://localhost:4840/ofi/demo
```

The service starts in normal operation mode:

- `scenario`: `fill_weight_drift_demo`
- `drift_active`: `false`

Required demo process tags:

| Tag | Node ID | Normal value | Unit |
| --- | --- | --- | --- |
| `filler_f_201.fill_weight` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight` | `500.12` | `g` |
| `filler_f_201.filler_nozzle_pressure` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure` | `2.1` | `bar` |
| `line_2.line_speed` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.LineSpeed` | `120.0` | `bottles_per_min` |

Required demo state tags:

| Tag | Node ID | Startup value |
| --- | --- | --- |
| `scenario` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.Scenario` | `fill_weight_drift_demo` |
| `drift_active` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.DriftActive` | `false` |

Demo control methods:

| Method | Node ID | Behavior |
| --- | --- | --- |
| `StartDrift` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.StartDrift` | Switches to `fill_weight_drift_demo_gradual_drift`, sets `drift_active=true`, and begins deterministic fill-weight drift. Repeated calls are safe and return `already_active`. |
| `ResetDemo` | `ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.ResetDemo` | Returns the simulator to normal-mode values, sets `scenario=fill_weight_drift_demo`, and sets `drift_active=false`. |

Drift timing is compressed for an 8-10 minute demo. After `StartDrift`, the
server updates once per second. Fill weight increases by `0.45 g` per update,
filler nozzle pressure increases by `0.015 bar` per update, and final fill
weight follows the drifting fill-weight value. Normal-mode values do not drift
until `StartDrift` is called.

Startup logs include the endpoint, namespace URI, scenario name, drift flag, and
a warning that the service is simulator-backed demo infrastructure.

## Connect Simulator Output To Ingestion

After generating JSONL, pass the same path to ingestion:

```bash
make simulate SCENARIO=gradual_drift OUTPUT=.local/events/gradual_drift.jsonl
make ingest INPUT=.local/events/gradual_drift.jsonl
```

Ingestion validates each line against the shared Factory Event contracts,
appends accepted events to the local JSONL event store, and writes invalid
records to the dead-letter file. The accepted event store is then used by
Process Sentinel:

```bash
make sentinel-run
```

The default paths are:

- Generated simulator output: `.local/events/<scenario>.jsonl`
- Accepted event store: `.local/storage/events.jsonl`
- Dead-letter records: `.local/storage/dead_letter.jsonl`

## Scenario Definition Format

Scenario definitions live in `factory_simulator.scenarios`. They describe the
demo factory context before events are generated, so scenario behavior can stay
consistent across tests, docs, CLI usage, and future fixture work.

The format includes:

- Scenario metadata: name, type, description, default seed, default count, and duration.
- Line context: site, area, line, work order, and optional batch.
- Assets: stable asset IDs, names, and asset types.
- Process tags: signal ID, signal name, asset, unit, baseline value, normal range, target, drift or excursion parameters, and noise band.
- Quality markers: measurement name, asset, unit, specification limits, sample cadence, and failure severity.
- Output settings: current output format and default local path.

Example scenario definition shape:

```json
{
  "metadata": {
    "name": "gradual_drift",
    "scenario_type": "gradual_drift",
    "description": "Fill weight and nozzle pressure drift upward after a stable baseline.",
    "default_seed": 42,
    "default_count": 24,
    "duration_minutes": 24
  },
  "line_context": {
    "site_id": "site_demo",
    "area_id": "area_packaging",
    "line_id": "line_1",
    "work_order_id": "wo_1001"
  },
  "product": {
    "product_id": "prod_demo_tablets",
    "product_name": "Demo Tablets"
  },
  "assets": [
    {
      "asset_id": "asset_filler_1",
      "asset_name": "Filler 1",
      "asset_type": "filler"
    },
    {
      "asset_id": "asset_checkweigher_1",
      "asset_name": "Checkweigher 1",
      "asset_type": "checkweigher"
    }
  ],
  "process_tags": [
    {
      "signal_id": "fill_weight",
      "signal_name": "Fill Weight",
      "asset_id": "asset_filler_1",
      "unit": "g",
      "baseline_value": 500.0,
      "normal_min": 495.0,
      "normal_max": 505.0,
      "target_value": 500.0,
      "drift_per_step": 0.33,
      "noise_band": 0.25
    }
  ],
  "quality_markers": [
    {
      "measurement_name": "Final Fill Weight",
      "asset_id": "asset_checkweigher_1",
      "unit": "g",
      "spec_min": 495.0,
      "spec_max": 505.0,
      "every_n_samples": 3,
      "severity_on_fail": "high"
    }
  ],
  "output": {
    "format": "jsonl",
    "default_path": ".local/events/gradual_drift.jsonl"
  }
}
```
