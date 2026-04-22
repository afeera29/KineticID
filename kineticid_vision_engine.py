"""
KineticID - Vision engine
"""

from flask import Flask, render_template, Response, request, jsonify
import cv2
import numpy as np
from scipy.interpolate import interp1d
from scipy.signal import find_peaks
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import IsolationForest
import pickle
import os
import time
import sqlite3
from datetime import datetime
import threading
import paho.mqtt.client as mqtt
import traceback

try:
    import mediapipe as mp
    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils
    pose = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        smooth_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    MEDIAPIPE_OK = True
except Exception as e:
    print(f"[ERROR] MediaPipe: {e}")
    MEDIAPIPE_OK = False

import logging
import json
import asyncio
import os
from dotenv import load_dotenv

# Load the environment variables from the .env file
load_dotenv()

try:
    import winsound
except ImportError:
    pass # Mac/Linux fallback

try:
    from telegram_integration import integrate_telegram_with_flask_app
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    
# Fetch variables securely from .env
MQTT_BROKER = os.getenv("MQTT_BROKER", "192.168.70.11") # Provides a fallback just in case
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))           # Converted to int because env vars are strings
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "kineticid/access")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_ADMIN_ID = os.getenv("TELEGRAM_ADMIN_ID")

# Safety check to ensure the token loaded properly
if not TELEGRAM_BOT_TOKEN:
    print("[WARNING] Telegram Bot Token not found in .env file! Alerting will fail.")

# Initialize Project Folders
for folder in ['models', 'logs', 'static', 'templates', 'facial_photos', 'exports']:
    os.makedirs(folder, exist_ok=True)

# ==========================================
# DATABASE INITIALIZATION (MAX SCHEMA)
# ==========================================

def init_db():
    """Initializes the multi-table SQLite database for Gait Biometrics."""
    try:
        conn = sqlite3.connect('kinetic_database.db', check_same_thread=False)
        c = conn.cursor()
        
        # User Metadata Table
        c.execute('''CREATE TABLE IF NOT EXISTS Users 
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      name TEXT UNIQUE, 
                      svm_model_path TEXT,
                      isolation_model_path TEXT,
                      num_cycles INTEGER DEFAULT 0,
                      mean_stride_ratio REAL DEFAULT 0.0,
                      mean_arm_swing REAL DEFAULT 0.0,
                      enrolled_at TIMESTAMP,
                      last_verified TIMESTAMP,
                      total_attempts INTEGER DEFAULT 0,
                      successful_attempts INTEGER DEFAULT 0,
                      average_confidence REAL DEFAULT 0,
                      status TEXT DEFAULT 'active')''')
        
        # Access Logs for Dashboard Analytics
        c.execute('''CREATE TABLE IF NOT EXISTS Access_Logs 
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      user_name TEXT, 
                      status TEXT, 
                      confidence REAL,
                      stride_ratio REAL,
                      arm_swing REAL,
                      knee_angle REAL,
                      torso_lean REAL,
                      latency_ms REAL,
                      timestamp TIMESTAMP,
                      ip_address TEXT)''')

        # System Health Performance Table
        c.execute('''CREATE TABLE IF NOT EXISTS System_Events
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      event_type TEXT,
                      description TEXT,
                      severity TEXT,
                      timestamp TIMESTAMP)''')
        
        conn.commit()
        conn.close()
        print("[✓] Database Engine: STABLE")
    except Exception as e:
        print(f"[ERROR] Database Init Failed: {e}")

init_db()

# ==========================================
# GLOBAL STATE & IOT CONTROLS
# ==========================================

class KineticSystemState:
    def __init__(self):
        self.lock = threading.Lock()
        self.mode = "VERIFY"
        self.current_user_name = "Unknown"
        self.gait_cycles = []
        self.frame_count = 0
        self.display_text = "SYSTEM ARMED: WAITING"
        self.display_color = (0, 255, 255)
        self.last_action_time = time.time()
        self.current_metrics = {
            'stride_ratio': 0.0,
            'arm_swing': 0.0,
            'knee_angle': 0.0,
            'torso_lean': 0.0,
            'fps': 0
        }

    def update(self, **kwargs):
        with self.lock:
            for k, v in kwargs.items():
                if hasattr(self, k): setattr(self, k, v)

state = KineticSystemState()
mqtt_client = None
telegram_manager = None

def init_mqtt():
    """Initializes MQTT connection for hardware actuators."""
    global mqtt_client
    try:
        mqtt_client = mqtt.Client()
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()
        print("[✓] MQTT Smart Lock Broker: CONNECTED")
    except:
        print("[⚠] MQTT Broker NOT FOUND (Physical Lock Offline)")

def unlock_door(user):
    if mqtt_client:
        mqtt_client.publish(MQTT_TOPIC, "UNLOCK") # Send simple string

# ==========================================
# GAIT BIOMETRIC ALGORITHMS
# ==========================================

class GaitFeatureExtractor:
    """Calculates 8 specific biometric markers from body landmarks."""
    
    @staticmethod
    def calculate_angle(p1, p2, p3):
        a = np.array([p1.x - p2.x, p1.y - p2.y])
        b = np.array([p3.x - p2.x, p3.y - p2.y])
        cos_angle = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6)
        return np.degrees(np.arccos(np.clip(cos_angle, -1.0, 1.0)))

    @staticmethod
    def extract_features(landmarks):
        lm = landmarks.landmark
        
        # Skeleton Extraction
        nose = lm[mp_pose.PoseLandmark.NOSE]
        l_heel, r_heel = lm[29], lm[30]
        l_wrist, r_wrist = lm[15], lm[16]
        l_shoulder, r_shoulder = lm[11], lm[12]
        l_hip, r_hip = lm[23], lm[24]
        l_knee, r_knee = lm[25], lm[26]
        l_ankle, r_ankle = lm[27], lm[28]

        # Visibility Check to filter noise
        if l_heel.visibility < 0.4 or r_heel.visibility < 0.4:
            return None
        
        # 1. Height-Normalized Stride
        height = abs(l_heel.y - nose.y)
        stride = abs(l_heel.x - r_heel.x)
        stride_ratio = stride / height if height > 0 else 0
        
        # 2. Arm Swing Range
        arm_swing = abs(l_wrist.x - r_wrist.x)
        
        # 3. Postural Torso Lean
        torso_lean = GaitFeatureExtractor.calculate_angle(l_shoulder, l_hip, l_knee)
        
        # 4. Joint Flexion (Knee)
        knee_angle = GaitFeatureExtractor.calculate_angle(l_hip, l_knee, l_ankle)
        
        # 8-Marker Detailed Feature Vector
        vector = [
            stride_ratio, 
            arm_swing, 
            torso_lean, 
            knee_angle,
            abs(l_hip.x - r_hip.x),           # Pelvic Width
            abs(l_shoulder.y - r_shoulder.y),   # Shoulder Plane Deviation
            abs(l_wrist.y - r_wrist.y),       # Vertical Arm Displacement
            min(stride, arm_swing) / (max(stride, arm_swing) + 1e-6) # Gait Symmetry
        ]
        
        return {
            'stride_ratio': stride_ratio,
            'arm_swing': arm_swing,
            'knee_angle': knee_angle,
            'torso_lean': torso_lean,
            'vec': np.array(vector)
        }

def normalize_cycle(data, target=100):
    """Normalizes walking cycles to a 100-frame baseline using Linear Interpolation."""
    if len(data) < 12: return None
    try:
        data = np.array(data)
        t_orig = np.linspace(0, 1, num=len(data))
        t_new = np.linspace(0, 1, num=target)
        norm = np.zeros((target, data.shape[1]))
        for i in range(data.shape[1]):
            norm[:, i] = interp1d(t_orig, data[:, i], kind='linear', fill_value="extrapolate")(t_new)
        return norm.flatten()
    except Exception as e:
        print(f"[DEBUG] Normalization Error: {e}")
        return None

# ==========================================
# AI TRAINING & VERIFICATION MODULES
# ==========================================

def log_access_database(user, status, conf, feat, lat):
    """Thread-safe logging of biometric events to SQLite."""
    try:
        conn = sqlite3.connect('kinetic_database.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("""INSERT INTO Access_Logs 
                     (user_name, status, confidence, stride_ratio, arm_swing, knee_angle, torso_lean, latency_ms, timestamp) 
                     VALUES (?,?,?,?,?,?,?,?,?)""",
                  (user, status, conf, feat['stride_ratio'], feat['arm_swing'], feat['knee_angle'], feat['torso_lean'], lat, 
                   datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        
        if status == "GRANTED":
            c.execute("""UPDATE Users SET 
                         successful_attempts = successful_attempts + 1, 
                         total_attempts = total_attempts + 1, 
                         last_verified = ? WHERE name=?""", (datetime.now(), user))
        else:
            c.execute("UPDATE Users SET total_attempts = total_attempts + 1 WHERE name=?", (user,))
        
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"Database Logging Error: {e}")

def train_biometric_model(name, cycles):
    """Generates a biometric reference vector for the user's walk."""
    try:
        safe_name = name.lower().replace(" ", "_")
        path = f"models/{safe_name}_svm.pkl"
        
        # Calculate the mean profile directly
        mean_profile = np.mean(cycles, axis=0)
        
        # Extract dashboard telemetry scalars
        v_train = mean_profile.reshape(-1, 8)
        db_stride = float(np.mean(v_train[:, 0]))
        db_arm = float(np.mean(v_train[:, 1]))
        
        # We save a dict so verify_biometric_walk knows it's the new cosine sim profile
        with open(path, "wb") as f:
            pickle.dump({"type": "mean_profile", "data": mean_profile}, f)
        
        conn = sqlite3.connect('kinetic_database.db')
        c = conn.cursor()
        c.execute("""UPDATE Users SET svm_model_path=?, num_cycles=?, mean_stride_ratio=?, mean_arm_swing=?, enrolled_at=?, status='active' 
                     WHERE name=?""", (path, len(cycles), db_stride, db_arm, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name))
        conn.commit()
        conn.close()
        print(f"\n[AI SUCCESS] Profile created for {name}. {len(cycles)} cycles used.")
    except Exception as e:
        print(f"[AI ERROR] Model Generation: {e}")

def verify_biometric_walk(vec):
    """Compares current walk against active profiles using Normalized Z-Score MAE."""
    conn = sqlite3.connect('kinetic_database.db')
    c = conn.cursor()
    c.execute("SELECT name, svm_model_path FROM Users WHERE status='active'")
    users = c.fetchall()
    conn.close()
    
    best_user, best_score = None, -1
    
    for name, path in users:
        if path and os.path.exists(path):
            try:
                with open(path, "rb") as f: 
                    model_data = pickle.load(f)
                
                # Biometric Z-Score Standardization (stable for cross-person isolation)
                if isinstance(model_data, dict) and model_data.get('type') == 'mean_profile':
                    mean_vec = model_data['data']
                    
                    # Re-shape flat vector (800) into frames (100) and features (8)
                    v_train = mean_vec.reshape(-1, 8)
                    v_test = vec.reshape(-1, 8)
                    
                    # Standardize BOTH using the Enrolled Profile's geometry
                    # This ensures an imposter with similar rhythm but different physical height/angles generates massive MAE anomalies
                    mean_t = np.mean(v_train, axis=0)
                    
                    # Establish a biological variance floor to prevent mathematical explosion.
                    # We use a dynamically scaled floor (5% of the feature's natural mean, minimum 0.01)
                    # to prevent small-scale features [0.0, 1.0] from being completely wiped out by a massive clamp.
                    std_t = np.std(v_train, axis=0)
                    min_stds = np.maximum(0.05 * np.abs(mean_t), 0.01)
                    std_t = np.maximum(std_t, min_stds)
                    
                    z_train = (v_train - mean_t) / std_t
                    z_test = (v_test - mean_t) / std_t
                    
                    # Calculate Mean Absolute Error across standard deviations
                    mae = np.mean(np.abs(z_train - z_test))
                    
                    # Map to strict confidence percentile (centered at mae=1.4 to punish subtle impostors)
                    # For identical users, MAE is ~0.7 to 1.0, yielding 75-98% confidence
                    # For impostors, MAE is typically > 1.5, yielding < 40% confidence
                    # Widened the sigmoid curve to account for 30 FPS webcam phase shifting
                    confidence = 1.0 / (1.0 + np.exp(3 * (mae - 1.7)))
                else:
                    # Legacy fallback
                    raw_score = model_data.decision_function([vec])[0]
                    confidence = 1.0 / (1.0 + np.exp(-raw_score * 5))
                    
                if confidence > best_score:
                    best_user, best_score = name, confidence
            except Exception as e: 
                print(f"[ERROR] Verifying {name}: {e}")
                continue
                
    return best_user, best_score

# ==========================================
# CORE REAL-TIME VIDEO PIPELINE
# ==========================================

def generate_frames():
    """Main vision loop: Landmark extraction -> Feature Vector -> AI Verification."""
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    local_buffer, local_history = [], []
    fps_start_time = time.time()

    while True:
        success, frame = cap.read()
        if not success: break
        
        state.frame_count += 1
        p_start = time.time()
        
        if state.frame_count % 30 == 0:
            end = time.time()
            fps = 30 / (end - fps_start_time)
            state.update(current_metrics={'fps': round(fps, 1)})
            fps_start_time = time.time()

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        if time.time() - state.last_action_time > 4:
            if state.mode == "ENROLL":
                p = int((len(state.gait_cycles)/5)*100)
                state.update(display_text=f"ENROLLING {p}%: CONTINUE WALKING", display_color=(0, 165, 255))
            else:
                state.update(display_text="SYSTEM ARMED: WAITING FOR GAIT", display_color=(0, 255, 255))

        if res.pose_landmarks:
            mp_drawing.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)
            feat = GaitFeatureExtractor.extract_features(res.pose_landmarks)
            
            if feat:
                state.update(current_metrics={
                    'stride_ratio': round(feat['stride_ratio'], 3),
                    'arm_swing': round(feat['arm_swing'], 3),
                    'knee_angle': round(feat['knee_angle'], 1),
                    'torso_lean': round(feat['torso_lean'], 1)
                })
                
                local_buffer.append(feat['vec'])
                local_history.append(feat['stride_ratio'])
                if len(local_history) > 40: local_history.pop(0)

                if len(local_history) >= 20:
                    peaks, _ = find_peaks(local_history, height=0.12, distance=12)
                    
                    if len(peaks) > 0 and len(local_buffer) > 15:
                        norm = normalize_cycle(local_buffer)
                        if norm is not None:
                            if state.mode == "ENROLL":
                                state.gait_cycles.append(norm)
                                #winsound.Beep(1000, 150)
                                print(f"[⚙️ ENROLLMENT] Captured Cycle {len(state.gait_cycles)}/5")
                                
                                if len(state.gait_cycles) >= 5:
                                    train_biometric_model(state.current_user_name, state.gait_cycles)
                                    state.update(mode="VERIFY", display_text="✓ PROFILE SAVED", display_color=(0, 255, 0), gait_cycles=[])
                                    #winsound.Beep(1500, 400)
                                state.update(last_action_time=time.time())

                            elif state.mode == "VERIFY":
                                # CHECK DB STATUS BEFORE ACCUSING INTRUDER
                                conn = sqlite3.connect('kinetic_database.db')
                                user_count = conn.execute("SELECT COUNT(*) FROM Users WHERE status='active'").fetchone()[0]
                                conn.close()

                                if user_count == 0:
                                    state.update(display_text="SYSTEM ARMED: NO USERS ENROLLED", display_color=(0, 255, 255))
                                    local_buffer, local_history = [], []
                                    continue 

                                u, c = verify_biometric_walk(norm)
                                lat = (time.time() - p_start) * 1000
                                
                                # Lowered threshold to 60% for real-world environmental variance
                                if u and c > 0.75:
                                    state.update(display_text=f"✓ GRANTED: {u.upper()}", display_color=(0, 255, 0), last_action_time=time.time())
                                    unlock_door(u); winsound.Beep(1200, 200)
                                    threading.Thread(target=log_access_database, args=(u, "GRANTED", c, feat, lat)).start()
                                else:
                                    state.update(display_text="✗ ACCESS DENIED", display_color=(0, 0, 255), last_action_time=time.time())
                                    threading.Thread(target=log_access_database, args=("UNKNOWN", "DENIED", c if u else 0, feat, lat)).start()
                                    winsound.Beep(400, 500)
                                    if TELEGRAM_AVAILABLE:
                                        asyncio.run(telegram_manager.send_intruder_alert(frame.copy(), "INTRUDER DETECTED", c if u else 0, "NOW"))
                        
                        local_buffer, local_history = [], []

        cv2.rectangle(frame, (0, 0), (640, 60), state.display_color, -1)
        text_col = (0,0,0) if state.display_color in [(0,255,0), (0,255,255)] else (255,255,255)
        cv2.putText(frame, state.display_text, (15, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, text_col, 2)
        
        ret, buf = cv2.imencode('.jpg', frame)
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buf.tobytes() + b'\r\n')

# ==========================================
# FLASK WEB CONTROLLER (DASHBOARD API)
# ==========================================

app = Flask(__name__, template_folder='templates', static_folder='static')

@app.route('/')
def index(): 
    return render_template('dashboard.html')

@app.route('/video_feed')
def video_feed(): 
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/start_enrollment', methods=['POST'])
def start_enroll_api():
    name = request.get_json().get('name', 'User').strip()
    conn = sqlite3.connect('kinetic_database.db'); c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO Users (name, enrolled_at) VALUES (?, ?)", (name, datetime.now()))
    conn.commit(); conn.close()
    
    state.update(mode="ENROLL", current_user_name=name, gait_cycles=[], display_text=f"WALK NOW: {name.upper()}", display_color=(0,165,255))
    return jsonify({"status": "Success", "user": name})

@app.route('/api/cancel_enrollment', methods=['POST'])
def cancel_enroll_api():
    state.update(mode="VERIFY", display_text="SYSTEM ARMED: WAITING FOR GAIT", display_color=(0, 255, 255), current_user_name="Unknown", gait_cycles=[])
    return jsonify({"status": "Cancelled"})

@app.route('/api/live_status')
def live_status_api():
    return jsonify({
        "mode": state.mode,
        "current_user_name": state.current_user_name,
        "gait_cycles": len(state.gait_cycles),
        "live_metrics": state.current_metrics,
        "fps": state.current_metrics.get('fps', 0)
    })

import time
APP_START_TIME = time.time()
def get_uptime_str():
    h, r = divmod(int(time.time() - APP_START_TIME), 3600)
    m, _ = divmod(r, 60)
    return f"{h}h {m}m"

@app.route('/api/dashboard-stats')
@app.route('/api/get_dashboard_data')
def get_stats():
    conn = sqlite3.connect('kinetic_database.db'); c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM Users WHERE status='active'"); total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM Access_Logs WHERE status='GRANTED'"); granted = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM Access_Logs WHERE status='DENIED'"); denied = c.fetchone()[0]
    
    c.execute("SELECT AVG(confidence), AVG(latency_ms) FROM Access_Logs")
    avg_res = c.fetchone()
    avg_conf = (avg_res[0] or 0.0)
    avg_proc = (avg_res[1] or 0.0)
    
    c.execute("SELECT strftime('%H:%M', timestamp), COUNT(*) FROM Access_Logs GROUP BY strftime('%H:%M', timestamp) LIMIT 10")
    daily = [{"date": r[0] if r[0] else datetime.now().strftime("%H:%M"), "count": r[1]} for r in c.fetchall()]
    if not daily:
        daily = [{"date": datetime.now().strftime("%H:%M"), "count": 0}]
        
    conn.close()
    return jsonify({
        "total_users": total, "granted": granted, "denied": denied,
        "success_rate": round((granted / (granted+denied) * 100), 1) if (granted+denied) > 0 else 0,
        "avg_confidence": avg_conf, "avg_processing_time": avg_proc,
        "uptime": get_uptime_str(), "total_frames": state.frame_count, "daily_stats": daily
    })

@app.route('/api/users')
def users_list_api():
    conn = sqlite3.connect('kinetic_database.db'); c = conn.cursor()
    c.execute("SELECT name, num_cycles, mean_stride_ratio, enrolled_at, total_attempts, successful_attempts FROM Users WHERE status='active'")
    data = []
    for r in c.fetchall():
        pct = (r[5]/r[4]*100) if r[4] > 0 else 0.0
        data.append({"name": r[0], "cycles": r[1], "stride_ratio": r[2] or 0.0, "registered": r[3] or "", "total_accesses": r[4], "success_rate": pct})
    conn.close()
    return jsonify({"users": data})

@app.route('/api/logs')
def full_logs_api():
    conn = sqlite3.connect('kinetic_database.db'); c = conn.cursor()
    c.execute("SELECT timestamp, user_name, status, confidence, stride_ratio, arm_swing, torso_lean, knee_angle, latency_ms FROM Access_Logs ORDER BY id DESC LIMIT 50")
    logs = []
    for r in c.fetchall():
        logs.append({"timestamp": r[0], "user_name": r[1], "status": r[2], "confidence": r[3] or 0.0, "stride_ratio": r[4] or 0.0, "arm_swing": r[5] or 0.0, "torso_angle": r[6] or 0.0, "knee_angle": r[7] or 0.0, "processing_time": r[8] or 0.0})
    conn.close()
    return jsonify({"logs": logs})

@app.route('/api/delete_user/<name>', methods=['DELETE'])
def delete_user(name):
    conn = sqlite3.connect('kinetic_database.db'); c = conn.cursor()
    c.execute("UPDATE Users SET status='inactive' WHERE name=?", (name,))
    conn.commit(); conn.close()
    return jsonify({"status": "Deleted"})

# ==========================================
# SYSTEM EXECUTION
# ==========================================

if __name__ == '__main__':
    print("\n" + "╔" + "═"*58 + "╗")
    print("║" + " "*17 + "KINETIC-ID BIOMETRIC v2.0" + " "*16 + "║")
    print("║" + " "*14 + "PASSIVE GAIT ANALYSIS DASHBOARD" + " "*13 + "║")
    print("╚" + "═"*58 + "╝\n")
    init_mqtt()
    if TELEGRAM_AVAILABLE:
        telegram_manager = integrate_telegram_with_flask_app(app, TELEGRAM_BOT_TOKEN, TELEGRAM_ADMIN_ID)
    app.run(debug=False, threaded=True, host='0.0.0.0', port=5000)