import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise Exception("GEMINI_API_KEY not found")

client = genai.Client(api_key=api_key)

# Fake sensor data for testing
readings = {
    "temp": 0,
    "humidity": 0,
    "moisture": 0,
    "gas": 0
}

# Fake ML prediction for testing
result = {
    "shelf_life_days": 18,
    "risk_level": "Medium",
    "confidence": 0.87,
    "spoilage_probability_pct": 32
}

prompt = f"""
You are an agricultural advisor specializing in onion storage.

Analyze the following sensor readings and ML prediction.

Sensor readings:
Temperature: {readings['temp']} °C
Humidity: {readings['humidity']} %
Moisture: {readings['moisture']} %
Gas: {readings['gas']} ppm

ML prediction:
Shelf life: {result['shelf_life_days']} days
Risk level: {result['risk_level']}
Confidence: {result['confidence']}
Spoilage probability: {result['spoilage_probability_pct']} %

Give practical recommendations for reducing onion spoilage.

Return ONLY JSON in this format:

{{
    "recommendation": "Short recommendation",
    "actions": [
        "First action",
        "Second action",
        "Third action"
    ]
}}
"""

try:
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )

    print("\nGemini Response:")
    print(response.text)

except Exception as e:
    print("\nGemini API Error:")
    print(e)