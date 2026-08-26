"""
OnionWatch — Multi-Head ANN for Shelf-Life / Risk / Spoilage Prediction
=========================================================================
Inputs (4):  Temperature_C, Humidity_%, Moisture_%, Gas_ppm
Outputs (3): Shelf_Life_Days (regression), Risk_Level (4-class classification),
             Spoilage_Probability_% (regression)

Architecture: shared trunk (64 -> 32 -> 16, ReLU) feeding three output heads.
"Model confidence" is NOT a trained label - it is read off at inference time
as the max softmax probability from the risk head.
"""

import numpy as np
import pandas as pd
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from sklearn.metrics import classification_report, mean_absolute_error, r2_score

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

SEED = 42
np.random.seed(SEED)
tf.random.set_seed(SEED)

# ---------------------------------------------------------------------------
# 1. Load data
# ---------------------------------------------------------------------------
DATA_PATH = "onion_shelf_life_dataset_large.xlsx"
df = pd.read_excel(DATA_PATH, sheet_name="Dataset")

FEATURES = ["Temperature_C", "Humidity_%", "Moisture_%", "Gas_ppm"]
X = df[FEATURES].values

# Known sensor ranges (from the reference table) used for consistent scaling
FEATURE_RANGES = {
    "Temperature_C": (20.0, 40.0),
    "Humidity_%": (50.0, 95.0),
    "Moisture_%": (30.0, 90.0),
    "Gas_ppm": (100.0, 1000.0),
}
scaler = MinMaxScaler()
scaler.fit(np.array([[v[0] for v in FEATURE_RANGES.values()],
                      [v[1] for v in FEATURE_RANGES.values()]]))
X_scaled = scaler.transform(X)

# Targets
y_shelf = df["Shelf_Life_Days"].values.astype("float32")
y_spoil = df["Spoilage_Probability_%"].values.astype("float32") / 100.0  # scale 0-1

risk_encoder = LabelEncoder()
y_risk_int = risk_encoder.fit_transform(df["Risk_Level"].values)
y_risk = keras.utils.to_categorical(y_risk_int, num_classes=len(risk_encoder.classes_))

# ---------------------------------------------------------------------------
# 2. Train / test split (stratified by risk class)
# ---------------------------------------------------------------------------
(X_train, X_test,
 y_shelf_train, y_shelf_test,
 y_spoil_train, y_spoil_test,
 y_risk_train, y_risk_test) = train_test_split(
    X_scaled, y_shelf, y_spoil, y_risk,
    test_size=0.2, random_state=SEED, stratify=y_risk_int
)

# ---------------------------------------------------------------------------
# 3. Build multi-head ANN
# ---------------------------------------------------------------------------
n_classes = len(risk_encoder.classes_)
inputs = keras.Input(shape=(4,), name="sensor_inputs")

# Shared trunk
x = layers.Dense(64, activation="relu", name="hidden_1")(inputs)
x = layers.Dropout(0.1)(x)
x = layers.Dense(32, activation="relu", name="hidden_2")(x)
x = layers.Dropout(0.1)(x)
shared = layers.Dense(16, activation="relu", name="hidden_3")(x)

# Head 1: Shelf life (regression)
shelf_out = layers.Dense(8, activation="relu", name="shelf_dense")(shared)
shelf_out = layers.Dense(1, activation="linear", name="shelf_life")(shelf_out)

# Head 2: Risk level (classification)
risk_out = layers.Dense(8, activation="relu", name="risk_dense")(shared)
risk_out = layers.Dense(n_classes, activation="softmax", name="risk_level")(risk_out)

# Head 3: Spoilage probability (regression, 0-1 -> displayed as %)
spoil_out = layers.Dense(8, activation="relu", name="spoil_dense")(shared)
spoil_out = layers.Dense(1, activation="sigmoid", name="spoilage_prob")(spoil_out)

model = keras.Model(inputs=inputs, outputs=[shelf_out, risk_out, spoil_out], name="OnionWatch_ANN")

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss={
        "shelf_life": "mse",
        "risk_level": "categorical_crossentropy",
        "spoilage_prob": "mse",
    },
    loss_weights={"shelf_life": 1.0, "risk_level": 1.0, "spoilage_prob": 1.0},
    metrics={
        "shelf_life": ["mae"],
        "risk_level": ["accuracy"],
        "spoilage_prob": ["mae"],
    },
)

model.summary()

# ---------------------------------------------------------------------------
# 4. Train
# ---------------------------------------------------------------------------
early_stop = keras.callbacks.EarlyStopping(
    monitor="val_loss", patience=15, restore_best_weights=True
)

history = model.fit(
    X_train,
    {"shelf_life": y_shelf_train, "risk_level": y_risk_train, "spoilage_prob": y_spoil_train},
    validation_split=0.15,
    epochs=150,
    batch_size=32,
    callbacks=[early_stop],
    verbose=2,
)

# ---------------------------------------------------------------------------
# 5. Evaluate on held-out test set
# ---------------------------------------------------------------------------
shelf_pred, risk_pred, spoil_pred = model.predict(X_test, verbose=0)

shelf_mae = mean_absolute_error(y_shelf_test, shelf_pred.flatten())
shelf_r2 = r2_score(y_shelf_test, shelf_pred.flatten())

spoil_mae = mean_absolute_error(y_spoil_test * 100, spoil_pred.flatten() * 100)
spoil_r2 = r2_score(y_spoil_test, spoil_pred.flatten())

risk_pred_labels = risk_encoder.inverse_transform(np.argmax(risk_pred, axis=1))
risk_true_labels = risk_encoder.inverse_transform(np.argmax(y_risk_test, axis=1))
risk_confidence = np.max(risk_pred, axis=1)  # this is "model confidence" at inference

print("\n=== TEST SET RESULTS ===")
print(f"Shelf Life  -> MAE: {shelf_mae:.2f} days | R2: {shelf_r2:.4f}")
print(f"Spoilage %  -> MAE: {spoil_mae:.2f} pts  | R2: {spoil_r2:.4f}")
print(f"Risk Level  -> Mean confidence: {risk_confidence.mean():.4f}")
print()
print(classification_report(risk_true_labels, risk_pred_labels))

# ---------------------------------------------------------------------------
# 6. Save model + preprocessing artifacts
# ---------------------------------------------------------------------------
model.save("onionwatch_ann_model.keras")

artifacts = {
    "feature_order": FEATURES,
    "feature_ranges": FEATURE_RANGES,
    "risk_classes": risk_encoder.classes_.tolist(),
    "test_metrics": {
        "shelf_life_mae_days": float(shelf_mae),
        "shelf_life_r2": float(shelf_r2),
        "spoilage_mae_pct": float(spoil_mae),
        "spoilage_r2": float(spoil_r2),
        "risk_mean_confidence": float(risk_confidence.mean()),
    },
}
with open("model_artifacts.json", "w") as f:
    json.dump(artifacts, f, indent=2)

# ---------------------------------------------------------------------------
# 7. Plots
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(15, 4))

axes[0].plot(history.history["shelf_life_loss"], label="train")
axes[0].plot(history.history["val_shelf_life_loss"], label="val")
axes[0].set_title("Shelf Life Loss (MSE)")
axes[0].legend()

axes[1].plot(history.history["risk_level_accuracy"], label="train")
axes[1].plot(history.history["val_risk_level_accuracy"], label="val")
axes[1].set_title("Risk Level Accuracy")
axes[1].legend()

axes[2].plot(history.history["spoilage_prob_loss"], label="train")
axes[2].plot(history.history["val_spoilage_prob_loss"], label="val")
axes[2].set_title("Spoilage Probability Loss (MSE)")
axes[2].legend()

plt.tight_layout()
plt.savefig("training_curves.png", dpi=120)

print("\nSaved: onionwatch_ann_model.keras, model_artifacts.json, training_curves.png")
