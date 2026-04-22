# KineticID: Complete Setup & Installation Guide

Welcome to the KineticID setup guide! This document will walk you through setting up the software environment, the hardware (ESP32 & Webcam), the MQTT communication broker, and running the full system.

---

## 1. Software Prerequisites

Ensure your system meets the following requirements before starting:
- **Operating System:** Windows 10/11, macOS, or Linux (Ubuntu 20.04+)
- **Python:** Version 3.8 or higher. (Verify with `python --version`)
- **Git** (optional): For cloning the repository.
- **Arduino IDE:** Required for uploading the C++ firmware to your ESP32.

---

## 2. Python Environment Setup

We recommend using a virtual environment to keep your dependencies isolated.

### Step 2.1: Create a Virtual Environment (Optional but Recommended)
Open your terminal (or Command Prompt / PowerShell) and navigate to the project folder:
```bash
cd KineticID_Afeera
python -m venv venv
```

Activate the environment:
- **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
- **Windows (CMD):** `.\venv\Scripts\activate.bat`
- **macOS/Linux:** `source venv/bin/activate`

### Step 2.2: Install Python Libraries
Install all necessary AI and web frameworks using pip:
```bash
pip install -r requirements.txt
```
*(Key packages include: `flask`, `opencv-python`, `mediapipe`, `scikit-learn`, `scipy`, `paho-mqtt`)*

---

## 3. MQTT Broker Installation (Mosquitto)

KineticID uses MQTT to securely trigger the smart lock (ESP32 microcontroller) using edge network protocols. You need an MQTT Broker running locally or on your network.

### Windows
1. Download [Mosquitto for Windows](https://mosquitto.org/download/).
2. Install it using the default settings.
3. Open a **new** command prompt and run:
   ```cmd
   mosquitto -v
   ```
   *Leave this window open. This acts as the central communication hub.*

### macOS (Using Homebrew)
```bash
brew install mosquitto
/opt/homebrew/sbin/mosquitto -c /opt/homebrew/etc/mosquitto/mosquitto.conf
```

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

---

## 🔧 4. Hardware Setup (ESP32 & Smart Lock)

The physical unlocking mechanism relies on an ESP32 microcontroller controlling a Servo motor mimicking a deadbolt.

### Wiring the Components
| ESP32 Pin | Component Pin | Color Code (Standard) |
|-----------|---------------|-----------------------|
| `GPIO 19` | Signal (PWM)  | Orange/Yellow         |
| `5V / VIN`| VCC / Power   | Red                   |
| `GND`     | Ground        | Brown/Black           |

### Uploading Firmware
1. Open up **Arduino IDE**.
2. Go to **Sketch → Include Library → Manage Libraries...** and install:
   - `PubSubClient` (by Nick O'Leary)
   - `ESP32Servo` (by Kevin Harrington)
3. Open the `kineticid_esp32_firmware.ino` file (if you haven't created it yet, base it on standard MQTT ESP32 subscriber examples).
4. **Important Variables to Update** in your `.ino` file:
   ```cpp
   const char* ssid = "YOUR_WIFI_NAME";
   const char* password = "YOUR_WIFI_PASSWORD";
   const char* mqtt_server = "192.168.1.X"; // The Local IP of your PC running Mosquitto
   ```
5. Select your ESP32 Board and Port, then click **Upload**.

---

## 5. Running the Complete System

Now that the software, database, hardware, and broker are configured, we are ready to launch!

### Step 5.1: Verify MQTT is running
Ensure your local Mosquitto broker is running in the background.

### Step 5.2: Launch the Vision Engine and Dashboard
The core logic and the Flask user interface have been beautifully integrated into a powerful single command.

Run the following in the project root folder:
```bash
python kineticid_vision_engine.py
```

### Step 5.3: Access the Dashboard
1. Open a web browser on the same PC or any mobile device on the same Wi-Fi.
2. Navigate to: `http://localhost:5000` or `http://<YOUR_LOCAL_IP>:5000`
3. You should see the KineticID Administrator Dashboard!

---

## 6. Calibrating Your First User

To authenticate correctly, the AI needs to build an baseline biometric walk profile (hyperplane). 

1. Stand up and ensure your webcam can see your full body (head to toes).
2. Through the Admin Dashboard, click the **"Enroll New User"** action.
3. Input your name and click Start.
4. Walk horizontally across the frame several times naturally. The AI requires precisely **5 complete gait cycles** to model standard physical deviances.
5. You'll hear a confirmation beep once your model is trained and saved in your local SQLite Database!

---

## 7. Troubleshooting

* **No Video Feed in Dashboard?**
  * Check if your Webcam is in use by another application.
  * Adjust `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` inside the python script if multiple cameras are connected.

* **"Broker Configuration Failed" Error in Terminal?**
  * Make sure `mosquitto` is actually running by typing `mosquitto -v` in a separate command window. 

* **The physical lock isn't moving!**
  * Did you update the ESP32 script with the correct Desktop IP?
  * Double check that the servo receives 5V (3.3V from ESP32 is sometimes insufficient for high-torque servos).
