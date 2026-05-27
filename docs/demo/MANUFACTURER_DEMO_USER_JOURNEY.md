# Manufacturer Runtime User Journey

## Purpose

This journey describes the current direction for showing FIP with external
Demo-Factory protocol data.

| Step | User goal | FIP surface |
| --- | --- | --- |
| 1 | Confirm source connectivity | Connections and Protocol Diagnostics |
| 2 | Review source inventory | Tag/Source Browser |
| 3 | See operational risk | Overview and Detections |
| 4 | Inspect evidence | Detection Detail with Evidence Timeline |
| 5 | Review recommendation | Recommendations |
| 6 | Preview investigation language | RCA/CAPA Draft |

## Data Boundary

Demo-Factory provides local protocol fixtures. FIP consumes those sources
through read-only connectors and normalizes readings into FactoryEvents before
Process Sentinel consumes them.

## Safety Boundary

The journey must not imply production readiness, writeback, product disposition,
QMS/MES writeback, electronic signatures, or autonomous action.
