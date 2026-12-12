# P1 sensor odometry workstream

| Run ID | Coverage | Result | Limitation |
|---|---|---|---|
| `run_20261212T142559424139Z_jeong-xps_sensor_odom_1e3f5e37` | Gaussian range-noise helper, synthetic scan | PASS: 6 CPU tests | No Isaac/PhysX measurement |
| `run_20261212T142653578020Z_jeong-xps_sensor_odom_1cf89851` | Python compile + synthetic scan | PASS: 6 CPU tests and py_compile | No ROS graph or simulation run |

Noise test uses a seeded synthetic RNG; no real sensor data or tuning values are represented. Sigma is configured by `--physics-lidar-noise-sigma` in meters and defaults to 0. Runtime publication remains GPU_VALIDATION_PENDING.

`graphs.py` remains TODO and `sim_config.yaml` defaults to the USD-stored graph. The USD is crate encoded in this environment and does not expose wheel joint names, wheel order, axes or dimensions through ordinary text inspection. Wheel odometry was not implemented with guessed coefficients.
