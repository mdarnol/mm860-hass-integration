# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-02-23

### Added

- Initial release.
- **Cover** entity — deploy (recall memory 1) and stow the mount, set absolute elevation position (0 – 100 %).
- **Sensor** entities — elevation, azimuth, temperature, TV current, left/right motor current, fault description, last event, firmware version, actuator positions, last memory index.
- **Binary sensor** entities — TV power, fault present, left/right at limit, position unknown.
- **Number** entity — set azimuth (−90° – +90°).
- **Button** entities — Home (stow), Recall Memory 1/2/3, Save Memory 1/2/3, Clear Fault, Jog Left/Right/Up/Down/Stop.
- **Switch** entity — Auto Lowering Power Sensing (ALPS).
- UI config flow with connection validation; options flow to change port and poll interval without re-setup.
- Async UDP client with per-command socket and configurable poll interval (5 – 60 s).
