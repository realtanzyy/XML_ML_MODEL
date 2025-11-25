"""
ML Model Retraining Script
Retrains the Random Forest and XGBoost models with current scikit-learn version
This script should be run from the XML_ML_MODEL folder
"""

import pandas as pd
import numpy as np
from pathlib import Path
import pickle
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
import warnings

warnings.filterwarnings('ignore')

print("=" * 70)
print("ML MODEL RETRAINING SCRIPT - Running from XML_ML_MODEL folder")
print("=" * 70)

# Check for training data in current directory
training_data_files = [
    "shape_training_annotations.csv",
    "training_dataset.csv",
]

training_file = None
for file in training_data_files:
    if Path(file).exists():
        training_file = file
        print(f"\n✓ Found training data: {file}")
        break

if training_file is None:
    print("\n❌ ERROR: No training data found!")
    print("Looking for:")
    for file in training_data_files:
        print(f"  - {file}")
    print("\nPlease run this script from the XML_ML_MODEL folder containing training data")
    exit(1)

# Load training data
print(f"\nLoading training data from {training_file}...")
df = pd.read_csv(training_file)
print(f"✓ Loaded {len(df)} samples")
print(f"✓ Columns: {list(df.columns)}")

# Prepare features and labels
print("\nPreparing features...")

# Identify feature columns (exclude 'id', 'label', 'target', 'should_remove', etc.)
exclude_cols = {'id', 'label', 'target', 'should_remove', 'block_id', 'xml_file', 'filename', 
                'block_type', 'type', 'shape_type', 'removal_score'}
feature_cols = [col for col in df.columns 
                if col.lower() not in exclude_cols 
                and not col.startswith('Unnamed')
                and col not in ['id', 'label', 'target']]

# If no features found, try all numeric columns except obvious targets
if len(feature_cols) == 0:
    feature_cols = [col for col in df.columns 
                    if df[col].dtype in [np.float64, np.int64, np.float32, np.int32]
                    and col.lower() not in exclude_cols]

# Identify target column
target_col = None
for col in ['target', 'should_remove', 'label']:
    if col in df.columns:
        target_col = col
        break

if target_col is None:
    print("❌ ERROR: No target column found!")
    print(f"Available columns: {list(df.columns)}")
    exit(1)

print(f"✓ Using {len(feature_cols)} features: {feature_cols[:5]}{'...' if len(feature_cols) > 5 else ''}")
print(f"✓ Using '{target_col}' as target")

# Prepare X and y
X = df[feature_cols].fillna(0)
y = df[target_col].astype(int)

print(f"\nDataset shape: {X.shape}")
print(f"Target distribution:\n{y.value_counts()}")

# Handle class imbalance if needed
if y.value_counts().min() < 5:
    print("\n⚠️ Warning: Very few samples in minority class")

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y if len(y.unique()) >= 2 else None
)

print(f"\n✓ Training set: {X_train.shape[0]} samples")
print(f"✓ Test set: {X_test.shape[0]} samples")

# Train Random Forest
print("\n" + "=" * 70)
print("TRAINING RANDOM FOREST MODEL")
print("=" * 70)

rf_model = RandomForestClassifier(
    n_estimators=100,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    random_state=42,
    n_jobs=-1,
    verbose=0
)

print("\nTraining Random Forest...")
rf_model.fit(X_train, y_train)

# Evaluate RF
rf_train_score = rf_model.score(X_train, y_train)
rf_test_score = rf_model.score(X_test, y_test)

print(f"✓ Random Forest Training Accuracy: {rf_train_score:.4f}")
print(f"✓ Random Forest Test Accuracy: {rf_test_score:.4f}")

# Train XGBoost
print("\n" + "=" * 70)
print("TRAINING XGBOOST MODEL")
print("=" * 70)

xgb_model = XGBClassifier(
    n_estimators=100,
    max_depth=7,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    verbose=0,
    use_label_encoder=False,
    eval_metric='logloss'
)

print("Training XGBoost...")
xgb_model.fit(X_train, y_train)

# Evaluate XGBoost
xgb_train_score = xgb_model.score(X_train, y_train)
xgb_test_score = xgb_model.score(X_test, y_test)

print(f"✓ XGBoost Training Accuracy: {xgb_train_score:.4f}")
print(f"✓ XGBoost Test Accuracy: {xgb_test_score:.4f}")

# Create trained_models directory if it doesn't exist
models_dir = Path("trained_models")
models_dir.mkdir(exist_ok=True)

# Save models
print("\n" + "=" * 70)
print("SAVING MODELS")
print("=" * 70)

rf_path = models_dir / "random_forest_tuned.pkl"
xgb_path = models_dir / "xgboost_tuned.pkl"

print(f"\nSaving Random Forest to {rf_path}...")
with open(rf_path, 'wb') as f:
    pickle.dump(rf_model, f)
print("✓ Saved successfully")

print(f"Saving XGBoost to {xgb_path}...")
with open(xgb_path, 'wb') as f:
    pickle.dump(xgb_model, f)
print("✓ Saved successfully")

# Save feature columns for reference
feature_info_path = models_dir / "feature_columns.pkl"
print(f"Saving feature columns to {feature_info_path}...")
with open(feature_info_path, 'wb') as f:
    pickle.dump(feature_cols, f)
print("✓ Saved successfully")

print("\n" + "=" * 70)
print("✅ RETRAINING COMPLETE!")
print("=" * 70)
print(f"\nModels saved to: {models_dir.absolute()}")
print(f"\nModel Performance Summary:")
print(f"  Random Forest Test Accuracy: {rf_test_score:.2%}")
print(f"  XGBoost Test Accuracy: {xgb_test_score:.2%}")
print(f"\nYour Streamlit app will now use these updated models!")
print("=" * 70)
