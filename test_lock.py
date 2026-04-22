import paho.mqtt.client as mqtt
import time

# --- MUST MATCH YOUR ESP32 SETTINGS ---
MQTT_BROKER = "192.168.0.128" # Your laptop's IP
MQTT_TOPIC = "kineticid/access"  # The topic the ESP32 is listening to

# Initialize Client
client = mqtt.Client("KineticID_Manual_Tester")

try:
    print(f"Connecting to broker at {MQTT_BROKER}...")
    client.connect(MQTT_BROKER, 1883, 60)
    
    # Send the raw string your ESP32 is looking for
    print("Sending UNLOCK command...")
    client.publish(MQTT_TOPIC, "UNLOCK")
    
    print("SUCCESS: Command sent. Check your ESP32 now!")
    time.sleep(1)
    client.disconnect()

except Exception as e:
    print(f"FAILED: Could not connect to broker. Error: {e}")