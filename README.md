# OctoDrive

An eight-wheel Arduino robot driven by two motors through gear trains, with WiFi smartphone control and a 3D-printed chassis and wheels.

## Status
Project setup. Design, firmware, assembly and physical validation are pending.

## Requirements
- Two motors drive four wheels per side through gear trains.
- Smartphone commands: forward, backward, left, right and stop over WiFi.
- Eight 3D-printed wheels and a 3D-printed chassis.
- Full wiring, assembly, programming and test documentation.
- Proposed safety behavior: stop when control commands are lost.

## Supplied hardware
Roboter-Bausatz kit RBS12948. The supplier manual identifies an Uno R3-compatible board, two geared DC motors and an L298N dual motor driver. Confirm actual parts and dimensions before wiring or CAD design. A WiFi shield is not listed in the kit and its model is pending.

Supplier: https://www.roboter-bausatz.de/p/bausatz-2wd-roboter-smart-car-arduino-kit

## Structure
| Folder | Contents |
| --- | --- |
| firmware | Arduino source and configuration examples |
| app | Smartphone controls |
| cad | Editable mechanical models |
| stl | Printable model exports |
| wiring | Circuit diagrams and pin assignments |
| docs | Requirements, decisions, assembly and results |
| tests | Software checks and hardware procedures |

See [workflow](docs/WORKFLOW.md) and [progress](docs/PROGRESS.md).
