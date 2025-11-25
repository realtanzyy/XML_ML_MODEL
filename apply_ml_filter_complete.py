"""
ML-based SVG filtering with proper feature encoding and scaling
Removes shapes predicted as class 0 (rectangles/squares) while preserving class 1 shapes
Uses the same encoding and scaling as the training script
"""

import pickle
import pandas as pd
import numpy as np
from lxml import etree
from sklearn.preprocessing import StandardScaler, LabelEncoder
import re
import os

def parse_svg_path_bounds(d_attribute):
    """Extract bounding box from SVG path d attribute."""
    if not d_attribute:
        return 0, 0, 0, 0
    
    numbers = re.findall(r'-?\d+\.?\d*', d_attribute)
    if not numbers:
        return 0, 0, 0, 0
    
    numbers = [float(n) for n in numbers]
    if len(numbers) < 2:
        return 0, 0, 0, 0
    
    coords_x = numbers[::2]
    coords_y = numbers[1::2]
    
    if not coords_x or not coords_y:
        return 0, 0, 0, 0
    
    min_x, max_x = min(coords_x), max(coords_x)
    min_y, max_y = min(coords_y), max(coords_y)
    width, height = max_x - min_x, max_y - min_y
    
    return min_x, min_y, width, height


# Configuration
TEST_SVG = "Training_SVG/BLKDIAG3_Frame_clean.svg"
MODEL_PATH = "trained_models/random_forest_tuned.pkl"
OUTPUT_SVG = "output_1.svg"

# Step 1: Load and fit encoders/scalers from training data
print("Preparing feature encoders and scalers...")
df_train = pd.read_csv("training_dataset_annotated.csv")

# Feature columns (same as training)
feature_cols = [col for col in df_train.columns 
                if col not in ['shape_id', 'svg_file', 'class', 'filename']]

categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']

# Create label encoders (fitting on training data)
label_encoders = {}
for col in categorical_cols:
    if col in df_train.columns:
        le = LabelEncoder()
        le.fit(df_train[col].astype(str))
        label_encoders[col] = le
        print(f"  {col}: {len(le.classes_)} classes")

# Create and fit scaler using training data
df_train_prepared = df_train.copy()
for col in categorical_cols:
    if col in df_train_prepared.columns:
        df_train_prepared[col] = label_encoders[col].transform(df_train_prepared[col].astype(str))

X_train = df_train_prepared[feature_cols]
scaler = StandardScaler()
scaler.fit(X_train)
print(f"✓ Scaler fitted on {len(X_train)} training samples")

# Step 2: Load the trained model
print(f"\nLoading trained Random Forest model...")
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)
print(f"✓ Model classes: {model.classes_}")

# Step 3: Parse test SVG
print(f"\nParsing SVG file: {TEST_SVG}")
tree = etree.parse(TEST_SVG)
root = tree.getroot()
ns = {'svg': 'http://www.w3.org/2000/svg'}
print(f"✓ SVG parsed successfully")

# Step 4: Extract paths and features
print("Extracting path elements and features...")
paths = root.findall(".//svg:path", ns) + root.findall(".//path")
print(f"Found {len(paths)} path elements")

features_data = []
element_data = []

for path_elem in paths:
    try:
        d_attr = path_elem.get('d', '')
        if not d_attr:
            continue
        
        x, y, width, height = parse_svg_path_bounds(d_attr)
        
        if width < 1 and height < 1:
            continue
        
        area = width * height
        aspect_ratio = width / height if height > 0 else 1.0
        perimeter = 2 * (width + height)
        
        fill_color = path_elem.get('fill', 'none')
        stroke_color = path_elem.get('stroke', 'none')
        stroke_width = float(path_elem.get('stroke-width', 0))
        description = path_elem.get('desc', '')
        
        is_black = 1 if (fill_color == '#000000' or stroke_color == '#000000') else 0
        
        # Determine shape_type based on attributes
        shape_type = 'path'
        if area > 0:
            if '#ffffff' in fill_color or 'white' in fill_color.lower():
                shape_type = 'rectangle'
            elif fill_color == 'none':
                shape_type = 'line'
        
        # Set original_type for paths
        original_type = 'path'
        
        feature_row = {
            'shape_type': shape_type,
            'original_type': original_type,
            'x': x,
            'y': y,
            'width': width,
            'height': height,
            'area': area,
            'aspect_ratio': aspect_ratio,
            'perimeter': perimeter,
            'fill_color': fill_color,
            'stroke_color': stroke_color,
            'stroke_width': stroke_width,
            'is_black': is_black,
            'description': description
        }
        
        features_data.append(feature_row)
        element_data.append(path_elem)
        
    except Exception as e:
        continue

print(f"✓ Extracted features from {len(features_data)} paths")

if len(features_data) == 0:
    print("ERROR: No valid paths found!")
    exit(1)

# Step 5: Encode and scale features
print("Encoding categorical features...")
df_features = pd.DataFrame(features_data)

# Apply label encoders (unknown values will cause errors, so handle them)
for col in categorical_cols:
    if col in df_features.columns:
        # For unknown categories, use the first class as default
        df_features[col] = df_features[col].apply(
            lambda x: label_encoders[col].transform([x])[0] 
            if x in label_encoders[col].classes_ 
            else 0
        )

# Select features in correct order
X_predict = df_features[feature_cols].values

# Apply scaler
print("Scaling features...")
X_scaled = scaler.transform(X_predict)

print(f"✓ Features prepared and scaled: {X_scaled.shape}")

# Step 6: Make predictions
print("\n" + "="*60)
print("MAKING ML PREDICTIONS")
print("="*60)
predictions = model.predict(X_scaled)

unique, counts = np.unique(predictions, return_counts=True)
print(f"\nPrediction distribution:")
for label, count in zip(unique, counts):
    action = "REMOVE (rectangles/squares)" if label == 0 else "KEEP (important content)"
    pct = 100 * count / len(predictions)
    print(f"  Class {label} - {action}: {count} shapes ({pct:.1f}%)")

# Step 7: Remove predicted shapes
indices_to_remove = np.where(predictions == 0)[0]
indices_to_keep = np.where(predictions == 1)[0]

print(f"\n>>> Will REMOVE {len(indices_to_remove)} shapes (class 0)")
print(f">>> Will KEEP {len(indices_to_keep)} shapes (class 1)")

if len(indices_to_remove) > 0:
    removed_widths = df_features.iloc[indices_to_remove]['width'].values
    removed_heights = df_features.iloc[indices_to_remove]['height'].values
    print(f"\nRemoved shape statistics:")
    print(f"  Width: min={removed_widths.min():.0f}, max={removed_widths.max():.0f}, avg={removed_widths.mean():.0f}")
    print(f"  Height: min={removed_heights.min():.0f}, max={removed_heights.max():.0f}, avg={removed_heights.mean():.0f}")

print("\nRemoving shapes from SVG...")
for idx in sorted(indices_to_remove, reverse=True):
    elem = element_data[idx]
    parent = elem.getparent()
    if parent is not None:
        parent.remove(elem)

print(f"✓ Removed {len(indices_to_remove)} elements")

# Step 8: Write output
print(f"\nWriting output to {OUTPUT_SVG}...")
try:
    output_content = etree.tostring(
        root, 
        pretty_print=False,
        xml_declaration=True, 
        encoding='UTF-8'
    )
    
    with open(OUTPUT_SVG, 'wb') as f:
        f.write(output_content)
    
    output_size = os.path.getsize(OUTPUT_SVG)
    print(f"✓ Output written successfully ({output_size:,} bytes)")
    
    # Validate
    test_tree = etree.parse(OUTPUT_SVG)
    print("✓ Output SVG is valid")
    
except Exception as e:
    print(f"✗ Error: {e}")
    raise

print("\n" + "="*60)
print("SUCCESS - ML-BASED FILTERING COMPLETE")
print("="*60)
print(f"Input:   {TEST_SVG}")
print(f"Output:  {OUTPUT_SVG}")
print(f"\nResults:")
print(f"  Paths analyzed:  {len(features_data)}")
print(f"  Paths removed:   {len(indices_to_remove)} (class 0)")
print(f"  Paths kept:      {len(indices_to_keep)} (class 1)")
