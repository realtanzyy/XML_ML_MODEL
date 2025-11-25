"""
ML-based SVG filtering with improved shape type detection
Detects rectangles vs other shapes based on path geometry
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
        return 0, 0, 0, 0, None
    
    # Extract command and coordinate sequences
    path_str = d_attribute.strip()
    
    # Check if it's a rectangle pattern: M x,y L ... L ... L ... Z
    # Rectangles typically have 4 line segments (M, L, L, L, Z)
    if re.match(r'M[\d\.-]+,[\d\.-]+ L[\d\.-]+,[\d\.-]+ L[\d\.-]+,[\d\.-]+ L[\d\.-]+,[\d\.-]+ (?:z|Z)', path_str):
        is_likely_rect = True
    else:
        is_likely_rect = False
    
    numbers = re.findall(r'-?\d+\.?\d*', path_str)
    if not numbers:
        return 0, 0, 0, 0, None
    
    numbers = [float(n) for n in numbers]
    if len(numbers) < 2:
        return 0, 0, 0, 0, None
    
    coords_x = numbers[::2]
    coords_y = numbers[1::2]
    
    if not coords_x or not coords_y:
        return 0, 0, 0, 0, None
    
    min_x, max_x = min(coords_x), max(coords_x)
    min_y, max_y = min(coords_y), max(coords_y)
    width, height = max_x - min_x, max_y - min_y
    
    return min_x, min_y, width, height, is_likely_rect


# Configuration
TEST_SVG = "Training_SVG/BLKDIAG3_Frame_clean.svg"
MODEL_PATH = "trained_models/random_forest_tuned.pkl"
OUTPUT_SVG = "output_1.svg"

# Step 1: Load and fit encoders/scalers from training data
print("Preparing feature encoders and scalers...")
df_train = pd.read_csv("training_dataset_annotated.csv")

feature_cols = [col for col in df_train.columns 
                if col not in ['shape_id', 'svg_file', 'class', 'filename']]

categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']

# Create label encoders
label_encoders = {}
for col in categorical_cols:
    if col in df_train.columns:
        le = LabelEncoder()
        le.fit(df_train[col].astype(str))
        label_encoders[col] = le
        if col == 'shape_type':
            print(f"  shape_type classes: {list(le.classes_)}")

# Create and fit scaler
df_train_prepared = df_train.copy()
for col in categorical_cols:
    if col in df_train_prepared.columns:
        df_train_prepared[col] = label_encoders[col].transform(df_train_prepared[col].astype(str))

X_train = df_train_prepared[feature_cols]
scaler = StandardScaler()
scaler.fit(X_train)
print(f"✓ Scaler fitted on {len(X_train)} training samples")

# Step 2: Load model
print(f"\nLoading trained Random Forest model...")
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)
print(f"✓ Model classes: {model.classes_}")

# Step 3: Parse SVG
print(f"\nParsing SVG file: {TEST_SVG}")
tree = etree.parse(TEST_SVG)
root = tree.getroot()
ns = {'svg': 'http://www.w3.org/2000/svg'}
print(f"✓ SVG parsed successfully")

# Step 4: Extract paths
print("Extracting path elements...")
paths = root.findall(".//svg:path", ns) + root.findall(".//path")
print(f"Found {len(paths)} path elements")

features_data = []
element_data = []
rect_count = 0
other_count = 0

for path_elem in paths:
    try:
        d_attr = path_elem.get('d', '')
        if not d_attr:
            continue
        
        x, y, width, height, is_likely_rect = parse_svg_path_bounds(d_attr)
        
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
        
        # Determine shape type based on geometry
        if is_likely_rect:
            shape_type = 'rectangle'
            rect_count += 1
        else:
            shape_type = 'line'  # Non-rectangle paths are likely lines
            other_count += 1
        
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
print(f"  Detected as rectangles: {rect_count}")
print(f"  Detected as other (lines): {other_count}")

if len(features_data) == 0:
    print("ERROR: No valid paths found!")
    exit(1)

# Step 5: Encode and scale
print("\nEncoding and scaling features...")
df_features = pd.DataFrame(features_data)

for col in categorical_cols:
    if col in df_features.columns:
        df_features[col] = df_features[col].apply(
            lambda x: label_encoders[col].transform([x])[0] 
            if x in label_encoders[col].classes_ 
            else 0
        )

X_predict = df_features[feature_cols].values
X_scaled = scaler.transform(X_predict)
print(f"✓ Features prepared: {X_scaled.shape}")

# Step 6: Predict
print("\n" + "="*60)
print("MAKING ML PREDICTIONS")
print("="*60)
predictions = model.predict(X_scaled)

unique, counts = np.unique(predictions, return_counts=True)
print(f"\nPrediction distribution:")
for label, count in zip(unique, counts):
    action = "REMOVE (rectangles)" if label == 0 else "KEEP (important)"
    pct = 100 * count / len(predictions)
    print(f"  Class {label} - {action}: {count} shapes ({pct:.1f}%)")

# Step 7: Remove and output
indices_to_remove = np.where(predictions == 0)[0]
indices_to_keep = np.where(predictions == 1)[0]

print(f"\n>>> Will REMOVE {len(indices_to_remove)} shapes")
print(f">>> Will KEEP {len(indices_to_keep)} shapes")

print("\nRemoving shapes from SVG...")
for idx in sorted(indices_to_remove, reverse=True):
    elem = element_data[idx]
    parent = elem.getparent()
    if parent is not None:
        parent.remove(elem)

print(f"✓ Removed {len(indices_to_remove)} elements")

# Step 8: Output
print(f"\nWriting output to {OUTPUT_SVG}...")
output_content = etree.tostring(
    root, 
    pretty_print=False,
    xml_declaration=True, 
    encoding='UTF-8'
)

with open(OUTPUT_SVG, 'wb') as f:
    f.write(output_content)

output_size = os.path.getsize(OUTPUT_SVG)
print(f"✓ Output written ({output_size:,} bytes)")

# Validate
test_tree = etree.parse(OUTPUT_SVG)
print("✓ Output SVG is valid")

print("\n" + "="*60)
print("SUCCESS")
print("="*60)
print(f"Input:   {TEST_SVG}")
print(f"Output:  {OUTPUT_SVG}")
print(f"Paths analyzed:  {len(features_data)}")
print(f"Paths removed:   {len(indices_to_remove)}")
print(f"Paths kept:      {len(indices_to_keep)}")
