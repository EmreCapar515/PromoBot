# PromoBot
Autonomous Advertisement Rover with Intelligent Path Execution and Real-Time Monitoring

PromoBot is a low-cost autonomous mobile advertising robot designed to replace static displays with movement-driven engagement. It integrates embedded motor control, reliable TCP communication, obstacle-aware navigation, and a web-based monitoring interface into a modular and scalable system.

------------------------------------------------------------

OVERVIEW

PromoBot provides:

- Autonomous path execution
- Manual remote control
- Intelligent obstacle detection
- Automatic WiFi reconnection
- Event-driven logging
- Real-time browser-based monitoring

The platform is designed to be affordable, replicable, and suitable for both research and commercial experimentation.

------------------------------------------------------------

SYSTEM ARCHITECTURE

1) Embedded Layer (Arduino + ESP-01)
- NEMA 17 stepper motors with A4988 drivers
- AccelStepper motion control
- 3x TCRT5000 IR sensors
- TCP communication via ESP-01
- Command queue processing
- 30-second automatic reconnection logic

2) Server Layer (Python)
- TCP socket communication
- Flask-based web server
- Internal rover state management
- Intelligent path execution logic
- JSON-based event logging

3) Web Interface
- Live status display
- Manual D-pad control
- Distance and angle configuration
- Multi-step autonomous path registry
- Emergency stop functionality
- Event log viewer

------------------------------------------------------------

COMMUNICATION PROTOCOL

Rover → Server:
READY  : Idle state
OK     : Command completed
OBJ    : Obstacle detected

Server → Rover:
P      : Enable path mode
X      : Emergency stop
S      : Status request
T      : Turn 180 degrees
F-XX   : Move forward XX cm
B-XX   : Move backward XX cm
L-XX   : Rotate left XX degrees
R-XX   : Rotate right XX degrees

------------------------------------------------------------

INTELLIGENT OBSTACLE LOGIC

When an obstacle is detected:
- Rover stops immediately
- Waits 3 seconds
- If the obstacle persists:
  - Less than 50% of path completed → Return to start
  - 50% or more completed → Continue to destination

This prevents unnecessary backtracking and improves efficiency.

------------------------------------------------------------

PERFORMANCE

- Path success rate: 95%
- Average position error: 4.2 cm
- Average angular error: 3.1 degrees
- TCP packet loss: 0%
- Active battery life: ~85 minutes

Switching from DC motors to stepper motors reduced trajectory deviation from ±8 cm to ±1.5 cm.

------------------------------------------------------------

HOW TO RUN

1. Upload firmware to Arduino.
2. Configure ESP-01 WiFi credentials and server IP.
3. Start the Python server:

   python server.py

4. Open in browser:

   http://localhost:5000

------------------------------------------------------------

PROJECT STRUCTURE

/embedded     - Arduino firmware
/server       - Python TCP + Flask server
/templates    - HTML templates
/static       - CSS and JavaScript
/logs         - Event log files

------------------------------------------------------------

FUTURE WORK

- SLAM-based mapping
- Dynamic path replanning (A*)
- Multi-rover coordination
- Battery monitoring system
- Computer vision integration

------------------------------------------------------------

LICENSE

Open-source project. Free to modify, extend, and deploy.
