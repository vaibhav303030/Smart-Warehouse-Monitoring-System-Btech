# OnionWatch Project Flow and AI Model Explanation

## 1. Project Overview

OnionWatch is an IoT + AI-based onion spoilage monitoring system. It combines:

- Sensor data collection from onion storage environment
- A Node.js backend for API and database services
- A React frontend dashboard for farmer monitoring
- An AI model to estimate shelf life, risk level, and spoilage probability

The project is designed for real-time monitoring of storage conditions such as:

- Temperature
- Humidity
- Moisture
- Gas concentration

This helps detect whether onion batches are safe, risky, or likely to spoil soon.

---

## 2. Full Project Working Flow

### A. Sensor Layer

The system expects sensor readings from an IoT device (for example, ESP32 + Blynk). The sensor values are:

- Temperature in °C
- Humidity in %
- Moisture in %
- Gas in ppm

In this project, the backend polls Blynk Cloud every 5 seconds using the Blynk poller in:

- [backend/services/blynkPoller.js](backend/services/blynkPoller.js)

This fetches values from virtual pins such as V0, V1, V3, and V4 and stores them in the MySQL table `sensor_readings`.

### B. Backend API Layer

The Express server starts in:

- [backend/index.js](backend/index.js)

It exposes API routes like:

- `/api/health`
- `/api/readings`
- `/api/predictions`
- `/api/auth`
- `/api/profile`

The backend acts as a bridge between:

- sensor data source
- AI prediction model
- database
- frontend React app

### C. Database Layer

The backend stores data in MySQL under tables such as:

- `sensor_readings` → current environmental readings
- `spoilage_predictions` → outputs from the AI model
- `users` / `farmers` → login and profile data

This is handled in controllers such as:

- [backend/controllers/readingsController.js](backend/controllers/readingsController.js)
- [backend/controllers/predictionsController.js](backend/controllers/predictionsController.js)

### D. Frontend Dashboard Layer

The frontend is in:

- [frontend-only/src/App.tsx](frontend-only/src/App.tsx)
- [frontend-only/src/pages/HomePage.tsx](frontend-only/src/pages/HomePage.tsx)
- [frontend-only/src/pages/SpoilagePage.tsx](frontend-only/src/pages/SpoilagePage.tsx)

The React app:

1. Checks whether the user is logged in
2. Loads the latest sensor readings from the backend
3. Loads profile details and alert information
4. Shows live gauge cards, charts, and spoilage predictions
5. Refreshes automatically on a timer

### E. AI Prediction Flow

The AI model is trained separately in:

- [aimodel/onionAI/train_onionwatch_ann.py](aimodel/onionAI/train_onionwatch_ann.py)

The trained model file is saved as:

- `onionwatch_ann_model.keras`
- `model_artifacts.json`

The model service in:

- [aimodel/service/app.py](aimodel/service/app.py)

can load the trained Keras model and serve predictions through an HTTP API.

The backend stores prediction results using the prediction endpoint so the frontend can display them.

---

## 3. End-to-End Execution Flow

```mermaid
flowchart TD
    A[ESP32 / IoT Sensor] --> B[Blynk Cloud]
    B --> C[Node Backend Poller]
    C --> D[MySQL sensor_readings]
    D --> E[Frontend Dashboard]
    D --> F[AI Model Service]
    F --> G[Prediction Result]
    G --> H[MySQL spoilage_predictions]
    H --> E
```

### Step-by-step

1. Sensors collect temperature, humidity, moisture, and gas values.
2. The Node backend fetches those values from Blynk Cloud.
3. Values are saved to the database.
4. The frontend requests them from `/api/readings` and renders live cards/charts.
5. The model reads the current sensor values and predicts:
   - remaining shelf life
   - spoilage risk level
   - spoilage probability
6. Prediction results are saved to `spoilage_predictions`.
7. The frontend reads the predictions and shows the risk card and recommendations.

---

## 4. What AI Model Concept Was Used?

The project uses an Artificial Neural Network (ANN), specifically a Multi-Head Neural Network.

### Why ANN?

An ANN is a learning model inspired by the structure of biological neurons. It learns patterns by adjusting weights between connected layers.

In this project, the model learns relationships between:

- temperature
- humidity
- moisture
- gas concentration

and the target outcomes:

- shelf life in days
- risk category
- spoilage percentage

This is a classic supervised machine learning problem.

---

## 5. Model Architecture Explained

The model in [aimodel/onionAI/train_onionwatch_ann.py](aimodel/onionAI/train_onionwatch_ann.py) is built as a multi-output ANN.

### Inputs

The model input is a 4-value feature vector:

- Temperature_C
- Humidity_%
- Moisture_%
- Gas_ppm

### Shared Hidden Layers

The network first processes the data through a shared trunk:

- Dense(64, ReLU)
- Dropout(0.1)
- Dense(32, ReLU)
- Dropout(0.1)
- Dense(16, ReLU)

This shared part learns general patterns from the sensor readings.

### Output Heads

Then it branches into 3 separate heads:

1. Shelf Life Head
   - predicts remaining shelf life in days
   - uses linear activation
   - trained as regression

2. Risk Level Head
   - predicts LOW, MEDIUM, or HIGH risk
   - uses softmax activation
   - trained as classification

3. Spoilage Probability Head
   - predicts spoilage probability as a value between 0 and 1
   - uses sigmoid activation
   - trained as regression

This is called a multi-task ANN because one model predicts multiple outputs at the same time.

---

## 6. Activation Functions Used

### ReLU

ReLU stands for Rectified Linear Unit.

It is used in hidden layers to introduce non-linearity.

Formula:

$$
ReLU(x) = max(0, x)
$$

This helps the model learn complex patterns from sensor data.

### Softmax

Softmax is used in the risk classification output.

It converts the model outputs into class probabilities.

Formula:

$$
softmax(z_i) = \frac{e^{z_i}}{\sum_j e^{z_j}}
$$

The predicted class is the one with the highest probability.

### Sigmoid

Sigmoid is used for spoilage probability output.

Formula:

$$
\sigma(x) = \frac{1}{1 + e^{-x}}
$$

This keeps the output between 0 and 1, which is useful for probability-like prediction.

---

## 7. Loss Functions and Training Logic

The model is trained using a multi-objective loss setup:

- Shelf life loss → MSE (Mean Squared Error)
- Risk level loss → Categorical Crossentropy
- Spoilage probability loss → MSE

### Why MSE?

MSE is used for regression because it penalizes large errors heavily.

$$
MSE = \frac{1}{n} \sum (y - \hat{y})^2
$$

### Why Categorical Crossentropy?

This is used for classification tasks, where the model must pick the correct class.

$$
CE = -\sum y_i \log(\hat{y}_i)
$$

The model also uses:

- Adam optimizer
- Early stopping
- Train-validation split
- MinMax scaling for feature normalization

---

## 8. Feature Scaling and Data Preprocessing

The training file uses `MinMaxScaler` to normalize the features into a common range.

This is important because the model works better when features share similar scales.

The features are normalized using:

- Temperature_C
- Humidity_%
- Moisture_%
- Gas_ppm

This ensures the ANN does not get biased by one large-number feature dominating the others.

---

## 9. Risk Classification Concept

The risk label is encoded using `LabelEncoder` and one-hot encoded before training.

Possible classes:

- LOW
- MEDIUM
- HIGH

At inference time, the model computes softmax probabilities over these classes. The final risk is the class with the highest probability.

The file also computes:

- mean confidence = max softmax probability across the classes

This confidence is used as a measure of how sure the model is about the risk level.

---

## 10. Model Evaluation

The project reports evaluation metrics such as:

- shelf life MAE
- spoilage MAE
- R² score
- risk classification report

From the saved artifact file:

- [aimodel/onionAI/model_artifacts.json](aimodel/onionAI/model_artifacts.json)

This indicates the trained model is not just an experiment; it is intended to be used in production for decision support.

---

## 11. Practical Interpretation of the AI Model

The ANN is acting like a decision support engine for onion storage management.

Example:

- High temperature + low moisture + high gas may indicate higher spoilage risk
- Model predicts shorter shelf life and higher spoilage probability
- The farmer receives warning, recommendation, and risk level

So the AI is not replacing the farmer; it is helping them make faster and smarter decisions.

---

## 12. Summary of the Complete System

The project works like this:

- Sensors collect onion storage data
- Backend stores readings in real time
- Model predicts shelf life, spoilage risk, and probability
- Predictions are saved and shown in the frontend
- Farmers can monitor conditions and act early

This combines IoT monitoring with machine learning for agricultural decision-making.

---

## 13. Final Conclusion

The AI concept used in this project is a Multi-Output Artificial Neural Network, built with TensorFlow/Keras.

It is a smart model that learns from environmental sensor features and predicts:

- how many days onion stock may remain usable
- whether the risk is low, medium, or high
- how likely the onion batch is to spoil

This is a strong example of a practical AI application in smart agriculture.
