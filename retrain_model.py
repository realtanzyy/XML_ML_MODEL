#!/usr/bin/env python3
"""
Quick model retraining script to fix the saved model that only has Class 0
"""

import pickle
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, accuracy_score

CURRENT_DIR = Path.cwd()
TRAINING_CSV = CURRENT_DIR / "training_dataset_annotated.csv"
MODEL_PATH = CURRENT_DIR / "trained_models" / "random_forest_tuned.pkl"

print("=" * 80)
print("RETRAINING RANDOM FOREST MODEL")
print("=" * 80)

# Load training data
df = pd.read_csv(TRAINING_CSV)
print(f"\n✓ Loaded {len(df)} training samples")
print(f"  Class distribution: {dict(df['class'].value_counts())}")

# Prepare features
feature_cols = [col for col in df.columns if col not in 
                ['shape_id', 'svg_file', 'class', 'filename']]
print(f"✓ Feature columns ({len(feature_cols)}): {feature_cols[:5]}...")

# Encode categorical features
df_prepared = df.copy()
categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']

label_encoders = {}
for col in categorical_cols:
    if col in df.columns:
        le = LabelEncoder()
        df_prepared[col] = le.fit_transform(df[col].astype(str))
        label_encoders[col] = le

# Prepare X and y
X = df_prepared[feature_cols]
y = df['class']

print(f"\n✓ Features prepared:")
print(f"  X shape: {X.shape}")
print(f"  y shape: {y.shape}")
print(f"  Classes: {sorted(y.unique())}")

# Scale features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\n✓ Data split:")
print(f"  Train: {len(X_train)} samples")
print(f"  Test: {len(X_test)} samples")
print(f"  Train class dist: {dict(pd.Series(y_train).value_counts())}")
print(f"  Test class dist: {dict(pd.Series(y_test).value_counts())}")

# Train Random Forest with tuned parameters
print(f"\n✓ Training Random Forest...")
model = RandomForestClassifier(
    n_estimators=180,
    max_depth=18,
    min_samples_split=4,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1,
    class_weight='balanced'
)

model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
y_pred_proba = model.predict_proba(X_test)

accuracy = accuracy_score(y_test, y_pred)
precision = precision_score(y_test, y_pred, average='weighted')
recall = recall_score(y_test, y_pred, average='weighted')
f1 = f1_score(y_test, y_pred, average='weighted')

print(f"\n✓ Model Performance:")
print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print(f"  Classes in model: {model.classes_}")

# Save model
import os
os.makedirs("trained_models", exist_ok=True)
with open(MODEL_PATH, 'wb') as f:
    pickle.dump(model, f)

print(f"\n✓ Model saved to {MODEL_PATH}")
print(f"\n✓ RETRAINING COMPLETE!")
