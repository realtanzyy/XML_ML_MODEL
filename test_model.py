"""
Test model on training data to verify it works correctly
"""

import pickle
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder

# Load training data
df_train = pd.read_csv("training_dataset_annotated.csv")

# Prepare features
feature_cols = [col for col in df_train.columns 
                if col not in ['shape_id', 'svg_file', 'class', 'filename']]

categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']

# Encode
df_prepared = df_train.copy()
label_encoders = {}
for col in categorical_cols:
    if col in df_train.columns:
        le = LabelEncoder()
        le.fit(df_train[col].astype(str))
        df_prepared[col] = le.transform(df_train[col].astype(str))
        label_encoders[col] = le

# Scale
X = df_prepared[feature_cols]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
y = df_train['class']

# Load model
with open('trained_models/random_forest_tuned.pkl', 'rb') as f:
    model = pickle.load(f)

# Test on training data
y_pred = model.predict(X_scaled)

from sklearn.metrics import confusion_matrix, classification_report, accuracy_score

print("Testing model on training data:")
print(f"\nAccuracy: {accuracy_score(y, y_pred):.4f}")
print(f"\nConfusion Matrix:")
cm = confusion_matrix(y, y_pred)
print(cm)
print(f"\nClassification Report:")
print(classification_report(y, y_pred))

# Check what a few sample rectangles look like
print("\n\nSample rectangles (class 0):")
rects = df_train[df_train['shape_type'] == 'rectangle'].head(3)
print(rects[['shape_type', 'width', 'height', 'fill_color', 'stroke_color', 'is_black']].to_string())

print("\n\nMaking predictions on sample rectangles:")
rect_indices = df_train[df_train['shape_type'] == 'rectangle'].index[:5]
for idx in rect_indices:
    X_sample = X_scaled[idx:idx+1]
    pred = model.predict(X_sample)[0]
    actual = y.iloc[idx]
    print(f"  Index {idx}: Actual={actual}, Predicted={pred}, Match={actual==pred}")
