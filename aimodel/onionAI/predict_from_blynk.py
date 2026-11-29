"""
OnionWatch — Predict Directly from Live Blynk Sensor Readings
=================================================================
This fetches the current temperature, humidity, moisture, and gas readings
straight from Blynk Cloud (same virtual pins as your blynkPoller.js) and
feeds them into the trained ANN model — no manual number-typing needed.

Blynk virtual pin mapping (must match your ESP32 code / blynkPoller.js):
    V0 -> temperature_celsius
    V1 -> humidity_percent
    V3 -> moisture_percent
    V4 -> gas_ppm

Files needed in the same folder:
    onionwatch_ann_model.keras
    model_artifacts.json
"""

import os
from pathlib import Path
from dotenv import load_dotenv
import json
import numpy as np
import requests
import time
from tensorflow import keras

import mysql.connector

# ---------------------------------------------------------------------------
# Config — same as blynkPoller.js. Put these in your environment instead of
# hardcoding, e.g.:  set BLYNK_TOKEN=your_token_here   (Windows)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / "backend" / ".env")


def require_env(name):
    value = os.environ.get(name)
    if not value or not value.strip():
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value.strip()


def database_port():
    try:
        port = int(require_env("DB_PORT"))
    except ValueError as error:
        raise RuntimeError("DB_PORT must be an integer.") from error
    if not 1 <= port <= 65535:
        raise RuntimeError("DB_PORT must be between 1 and 65535.")
    return port


BLYNK_TOKEN = require_env("BLYNK_TOKEN")
BLYNK_BASE = "https://blynk.cloud/external/api/get"
POLL_INTERVAL = 5

PIN_MAP = {
    "temperature": "V0",
    "humidity": "V1",
    "moisture": "V3",
    "gas": "V4",
}

# ---------------------------------------------------------------------------
# Load trained model + preprocessing info
# ---------------------------------------------------------------------------
model = keras.models.load_model("onionwatch_ann_model.keras")
artifacts = json.load(open("model_artifacts.json"))
ranges = artifacts["feature_ranges"]


def fetch_pin(pin):
    """Fetch one virtual pin value from Blynk Cloud (mirrors blynkPoller.js fetchPin)."""
    url = f"{BLYNK_BASE}?token={BLYNK_TOKEN}&{pin}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    val = float(resp.text.strip())
    return val


def fetch_live_readings():
    """Fetch all 4 sensor readings from Blynk in one go."""
    temperature = fetch_pin(PIN_MAP["temperature"])
    humidity = fetch_pin(PIN_MAP["humidity"])
    moisture = fetch_pin(PIN_MAP["moisture"])
    gas = fetch_pin(PIN_MAP["gas"])
    return {"temp": temperature, "humidity": humidity, "moisture": moisture, "gas": gas}


def predict(temp, humidity, moisture, gas):
    x = np.array([[
        (temp - ranges["Temperature_C"][0]) / (ranges["Temperature_C"][1] - ranges["Temperature_C"][0]),
        (humidity - ranges["Humidity_%"][0]) / (ranges["Humidity_%"][1] - ranges["Humidity_%"][0]),
        (moisture - ranges["Moisture_%"][0]) / (ranges["Moisture_%"][1] - ranges["Moisture_%"][0]),
        (gas - ranges["Gas_ppm"][0]) / (ranges["Gas_ppm"][1] - ranges["Gas_ppm"][0]),
    ]])

    shelf, risk, spoil = model.predict(x, verbose=0)
    risk_class = artifacts["risk_classes"][np.argmax(risk)]
    confidence = float(np.max(risk))



    return {
        "shelf_life_days": round(float(shelf[0][0]), 1),
        "risk_level": risk_class,
        "confidence": round(confidence, 3),
        "spoilage_probability_pct": round(float(spoil[0][0]) * 100, 1),
    }
######

BATCH_ID = "BATCH-001"
DB_CONFIG = {
    "host": require_env("DB_HOST"),
    "user": require_env("DB_USER"),
    "password": require_env("DB_PASSWORD"),
    "database": require_env("DB_NAME"),
    "port": database_port(),
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def save_prediction(readings, result):
    sql = """
    INSERT INTO spoilage_predictions
       (batch_id, predicted_shelf_life_days, spoilage_risk_level, confidence_score, spoilage_probability)
    VALUES (%s, %s, %s, %s, %s)
    """

    values = (
        BATCH_ID,
        result["shelf_life_days"],
        result["risk_level"],
        result["confidence"],
        result["spoilage_probability_pct"]
    )

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, values)
        conn.commit()
        cursor.close()
        conn.close()
        print("Prediction saved successfully.")
    except Exception as e:
        print(f"[DB] Failed to save prediction: {e}")
# Main loop — runs forever, same pattern as blynkPoller.js's setInterval
# ---------------------------------------------------------------------------
def poll_and_predict():
    try:
        readings = fetch_live_readings()
        result = predict(**readings)
        save_prediction(readings, result)
        print(
            f"[Live] temp={readings['temp']}°C  hum={readings['humidity']}%  "
            f"moist={readings['moisture']}%  gas={readings['gas']}ppm  "
            f"-> shelf_life={result['shelf_life_days']}d  risk={result['risk_level']} "
            f"(confidence={result['confidence']})  spoilage={result['spoilage_probability_pct']}%"
        )
        return result
    except Exception as e:
        # Log the error but keep the loop running, same as blynkPoller.js does
        print(f"[Live] Prediction error: {e}")
        return None
 
if __name__ == "__main__":
  while True:
        poll_and_predict()
        time.sleep(POLL_INTERVAL)
