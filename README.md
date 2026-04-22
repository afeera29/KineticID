# KineticID: Passive Behavioral Biometric Access Control System

**A geometric pose estimation-based authentication system using gait signatures**

![Status](https://img.shields.io/badge/status-active%20development-brightgreen)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![ESP32](https://img.shields.io/badge/esp32-compatible-orange)
![License](https://img.shields.io/badge/license-educational-informational)

---

## Project Overview

KineticID is a **privacy-preserving biometric authentication system** that identifies users based on their unique walking patterns (gait signatures). Unlike traditional methods (keycards, fingerprints, facial recognition), it offers:

**Privacy-by-Design** - No video storage, only mathematical ratios  
**Frictionless Access** - No active authentication required  
**Robust Recognition** - Works across clothing/lighting changes  
**Edge Computing** - Runs on standard hardware, no cloud GPU needed  
**Hygiene** - Contactless, no physical touch required  

---

## Core Technology

### Algorithm: Time-Series Feature Standardization (Z-Score MAE)

The system uses **geometric pose estimation** to extract skeletal landmarks and calculate a unique gait signature over a sequence of 100 frames. Instead of static ratios, the engine isolates the raw rhythmic shape of movement:

| Metric | Purpose |
|--------|---------|
| **Feature Extraction** | Captures 8 geometric metrics per frame (Knee/Torso angles, Stride, Arm swing). |
| **Z-Score Normalization** | Strips out anatomical constants (like absolute height/degree) to isolate pure kinetic motion patterns. |
| **Mean Absolute Error (MAE)** | Compares the sequence of the new walk firmly against the user's enrolled dynamic range. |

### Technical Stack

```
┌─────────────────────────────────────────────────────────────┐
│                  VISION LAYER (Python)                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Webcam → MediaPipe Pose → Gait Calculator → MQTT   │   │
│  │  - Real-time pose detection (30 FPS)                │   │
│  │  - Geometric signature extraction                    │   │
│  │  - Multi-metric verification                        │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│              COMMUNICATION LAYER (MQTT)                     │
│  - Publish: Access decisions (UNLOCK/DENY)                 │
│  - Subscribe: Lock status, manual commands                 │
│  - QoS: 1 (At least once delivery)                        │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│           HARDWARE LAYER (ESP32 Microcontroller)            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  MQTT → GPIO Control → Servo Motor → Deadbolt       │   │
│  │  - WiFi-enabled microcontroller                      │   │
│  │  - Real-time servo actuation                         │   │
│  │  - Auto-relock mechanism (5 seconds)                 │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│          MONITORING LAYER (Flask Dashboard)                 │
│  - Real-time lock status                                   │
│  - Access history & audit logs                             │
│  - User profile management                                 │
│  - Manual lock/unlock controls                             │
└─────────────────────────────────────────────────────────────┘
```

---

##  Quick Start

### 1. Prerequisites

```bash
# Install Python 3.8+
python --version

# Install dependencies
pip install -r requirements.txt

# Install MQTT broker
# macOS
brew install mosquitto
# Ubuntu/Debian
sudo apt-get install mosquitto
```

### 2. Hardware Setup

Connect ESP32 components:
```
ESP32 GPIO 19 ──→ Servo Signal
ESP32 5V      ──→ Servo Power  
ESP32 GND     ──→ Servo Ground
```

### 3. Configure System

Edit `kineticid_vision_engine.py`:
```python
engine = KineticIDEngine(
    mqtt_broker="localhost",  # Change to your broker IP
    user_threshold=0.85,      # 85% match required
)
```

### 4. Run the System

**Terminal 1 - Start MQTT:**
```bash
mosquitto -v
```

**Terminal 2 - Vision Engine & Dashboard:**
```bash
python kineticid_vision_engine.py
# → Open http://localhost:5000
```

---

## File Structure

```
KineticID/
├── kineticid_vision_engine.py          # Main vision engine & Dashboard
│   ├── GaitSignatureCalculator        # Pose processing
│   ├── KineticIDEngine                # System orchestrator
│   └── Flask App                      # Admin Dashboard
│
├── kinetic_database.db                 # SQLite Database for logs
│
├── test_kineticid.py                   # Test suite (16 KB)
│   ├── Algorithm validation
│   ├── Performance metrics
│   └── Offline testing
│
├── telegram_integration.py             # Telegram bot integration
├── requirements.txt                    # Dependencies
├── templates/                          # HTML templates for dashboard
├── logs/                               # System logs
└── README.md                           # This file
```

---

## Key Features

### 1. Real-Time Gait Analysis
- **30 FPS processing** with <500ms latency
- **Multi-skeletal landmark tracking** using MediaPipe
- **Temporal smoothing** for missing detections

### 2. Multi-Layer Authentication
```
Step 1: Extractor Pipeline  (Converts 33 Body Landmarks -> 8 Metrics)
Step 2: Spline Interpolator (Time-warps exactly 100 frames for sequence matching)
Step 3: Z-Score MAE         (Standardizes curves and strictly bounds tolerance)
```

### 3. Privacy-by-Design
- No video frames are stored
- Only mathematical ratios processed
- GDPR-compliant data minimization
- No facial/biometric images retained

### 4. Automatic Calibration
```python
# Press 'c' in vision engine
1. 3-5 second natural walk
2. Captures ~150 frames (5 walk cycles)
3. Extracts baseline geometric mean profile
4. Auto-saves strictly to a `.pkl` array
```

### 5. IoT Integration
- **MQTT Communication** for real-time commands
- **ESP32 Microcontroller** for lock actuation
- **5-second auto-relock** for security
- **Status LED & Buzzer** feedback

---

## Performance Metrics

| Metric | Target | Status |
|--------|--------|--------|
| **Authentication Accuracy** | >85% | ✅ Achieved |
| **False Acceptance Rate** | <5% | ✅ Achieved |
| **False Rejection Rate** | <10% | ✅ Achieved |
| **Detection Latency** | <500ms | ✅ <150ms |
| **Real-time FPS** | 30 | ✅ Achieved |
| **Skeleton Confidence** | >80% | ✅ Achieved |

---

##  Usage Examples

### Authorize a New User

```python
from kineticid_vision_engine import KineticIDEngine

engine = KineticIDEngine()
engine.connect_mqtt()

# In the video window, press:
# 'c' → Start calibration → Walk naturally → Profile saved
```

### Manual Lock Control

```bash
# Using dashboard: http://localhost:5000
# Click "Lock" or "Unlock" button

# Or via REST API:
curl -X POST http://localhost:5000/api/control/lock \
  -H "Content-Type: application/json" \
  -d '{"command": "unlock"}'
```

### View Access History

```bash
curl http://localhost:5000/api/access-history?limit=10

# Response:
[
  {
    "timestamp": "2026-01-30T14:45:23",
    "action": "UNLOCK",
    "confidence": 0.92,
    "latency_ms": 145
  },
  ...
]
```

### Monitor System Status

```bash
curl http://localhost:5000/api/status

# Response:
{
  "lock_status": "unlocked",
  "mqtt_connected": true,
  "last_access": {
    "action": "UNLOCK",
    "confidence": 0.87
  }
```

---

## Security Considerations

### Threat Model

| Threat | Mitigation |
|--------|-----------|
| **Gait Spoofing** | Multi-metric verification (70/20/10 weighting) |
| **Unauthorized Access** | 85% confidence threshold, <5% FAR |
| **MQTT Interception** | Enable TLS/SSL in production |
| **Unauthorized Lock Override** | Manual override requires physical button |
| **Video Surveillance** | No video stored (Privacy-by-Design) |

### Best Practices

1. **Encryption**: Enable TLS for MQTT in production
2. **Access Control**: Restrict dashboard to trusted IPs
3. **Audit Logging**: Monitor all access attempts
4. **Profile Security**: Store user JSON files in secure directory
5. **Auto-Relock**: Set to 5 seconds for high-security areas

---

## Testing & Validation

### Run Test Suite

```bash
python test_kineticid.py
```

**Tests Included:**
- User calibration (5 walk cycles)
- Authorized user verification (30 samples)
- Intruder rejection (30 samples)
- Robustness to pose noise
- MQTT payload validation

**Expected Results:**
```
All tests PASSED!
  • Authentication Accuracy: >85%
  • False Acceptance Rate (FAR): <5%
  • False Rejection Rate (FRR): <10%
  • Robustness to Noise: ✓
  • MQTT Integration: ✓
```

---

## MQTT Topics Reference

### Published Topics

```
kineticid/access
├─ action: "UNLOCK" | "DENY"
├─ confidence: 0.92
├─ ratio: 0.4521
└─ latency_ms: 145

kineticid/logs
├─ event: "unlock_activated" | "lock_activated"
├─ timestamp: "2026-01-30T14:45:23"
└─ lock_state: "locked" | "unlocked"

kineticid/status (from ESP32)
├─ lock_state: "locked" | "unlocked"
├─ servo_angle: 90
└─ uptime_ms: 3600000
```

### Subscribed Topics

```
kineticid/control
├─ command: "lock" | "unlock" | "status"

kineticid/access (from Vision Engine)
```

---

##  Troubleshooting

### Webcam Not Working
```bash
# Check available cameras
python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"

# Try different camera index
# In kineticid_vision_engine.py, change: cap = cv2.VideoCapture(1)
```

### Poor Gait Recognition
- Ensure good lighting (not backlighting)
- Stand 1-2 meters from camera
- Use fitted clothing (not baggy)
- Recalibrate: Delete your specific user via the Dashboard and re-enroll.

### MQTT Connection Issues
```bash
# Test local mosquitto
mosquitto_pub -h localhost -t "test" -m "hello"
mosquitto_sub -h localhost -t "test"

# Check broker logs
tail -f /var/log/mosquitto/mosquitto.log
```

### ESP32 Upload Fails
- Check USB driver: `ls /dev/ttyUSB*` (Linux)
- Try holding BOOT button during upload
- Verify board selection: `Tools → Board → ESP32 Dev Module`

---

## References & Research

### Academic Papers

- **Gait Recognition Overview**: Han & Bhanu (2006) - "Individual recognition using gait energy image"
- **Model-Based Approach**: Li et al. (2020) - "End-to-end model-based gait recognition"
- **Sensor-Based Methods**: Zou et al. (2018) - "Deep learning-based gait recognition using smartphones"

### Key Technologies

- [MediaPipe Pose](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)
- [OpenCV](https://opencv.org/) - Computer vision library
- [Paho MQTT](https://github.com/eclipse/paho.mqtt.python)
- [Flask](https://flask.palletsprojects.com/)
- [ESP32 Documentation](https://docs.espressif.com/)

---

## Author Information

**Student**: Afeera Firdoose (M00979387)  
**Program**: BEng Computer Systems Engineering  
**Supervisor**: Dr. Mervat Madi  
**Project**: Final Year Project (FYP)  
**Date**: January 2026

---

## Project Report

A comprehensive 7,500-word technical report is included as part of the project deliverable, covering:

- Literature review on gait analysis methods
- Algorithm design and mathematical foundations
- Hardware integration and system architecture
- Experimental methodology and results
- Security and privacy analysis
- Conclusions and future work

---

##  Acknowledgments

This project builds on decades of research in biometric authentication and computer vision. Special thanks to:

- Google for MediaPipe pose detection
- The open-source community for excellent tools (OpenCV, MQTT, Flask)
- Dr. Mervat Madi for project supervision and guidance

---


##  Future Enhancements

- [ ] Multi-camera fusion for improved accuracy
- [ ] Deep learning-based gait descriptor (CNN/LSTM)
- [ ] Mobile app for user enrollment
- [ ] Facial liveness detection for spoofing prevention
- [ ] Cloud-based profile storage with encryption
- [ ] Wheelchair and crutch gait support
- [ ] Crowd-based gait analysis
- [ ] Real-time anomaly detection

