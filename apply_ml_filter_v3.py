#!/usr/bin/env python3
"""
ML-Based SVG Filtering (FIXED VERSION): Use trained model to remove rectangles/squares
Uses proper XML parsing to avoid corruption
"""

import re
import csv
import math
import pickle
import numpy as np
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path
from sklearn.preprocessing import StandardScaler, LabelEncoder

# Register XML namespaces
ET.register_namespace('', 'http://www.w3.org/2000/svg')
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')

# ============================================================================
# CONFIGURATION
# ============================================================================

CURRENT_DIR = Path.cwd()
TEST_SVG = CURRENT_DIR / "Training_SVG" / "BLKDIAG3_Frame_anonymized.svg"
OUTPUT_SVG = CURRENT_DIR / "output_1.svg"
TRAINING_CSV = CURRENT_DIR / "training_dataset_annotated.csv"
MODEL_PATH = CURRENT_DIR / "trained_models" / "random_forest_tuned.pkl"

print("=" * 80)
print("ML-BASED SVG FILTERING - Proper XML Parsing")
print("=" * 80)

# ============================================================================
# LOAD TRAINING DATA & MODEL
# ============================================================================

print("\n1. Loading training data and model...")
print("-" * 80)

# Load training data
df_train = pd.read_csv(TRAINING_CSV)
print(f"[+] Loaded training data: {len(df_train)} shapes")

# Feature columns
feature_cols = [col for col in df_train.columns if col not in 
                ['shape_id', 'svg_file', 'class', 'filename']]

# Load model
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)
print(f"[+] Loaded trained Random Forest model")
print(f"    Classes: {model.classes_}")

# Create label encoders
label_encoders = {}
df_train_encoded = df_train.copy()

for col in ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']:
    if col in df_train.columns:
        le = LabelEncoder()
        df_train_encoded[col] = le.fit_transform(df_train[col].astype(str))
        label_encoders[col] = le

# Create scaler
scaler = StandardScaler()
scaler.fit(df_train_encoded[feature_cols])
print(f"[+] Created StandardScaler from training data")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def extract_coordinates(path_data):
    """Extract coordinates from SVG path."""
    if not path_data:
        return []
    coords = []
    pattern = r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?'
    numbers = re.findall(pattern, str(path_data))
    for i in range(0, len(numbers) - 1, 2):
        try:
            x, y = float(numbers[i]), float(numbers[i + 1])
            coords.append((x, y))
        except (ValueError, IndexError):
            continue
    return coords


def get_bounding_box(coords):
    """Calculate bounding box."""
    if not coords:
        return 0, 0, 0, 0, 0.0
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    width = abs(x_max - x_min)
    height = abs(y_max - y_min)
    aspect_ratio = width / height if height > 0 else 0
    return x_min, y_min, width, height, aspect_ratio


def classify_shape_type(tag, attrs, coords, width, height, aspect_ratio):
    """Classify shape type."""
    if tag == 'rect':
        if 0.85 <= aspect_ratio <= 1.15:
            return 'square'
        return 'rectangle'
    elif tag == 'circle':
        return 'circle'
    elif tag == 'ellipse':
        return 'ellipse'
    elif tag == 'polyline':
        return 'polyline'
    elif tag == 'polygon':
        return 'polygon'
    elif tag == 'line':
        return 'line'
    elif tag == 'path':
        # Heuristic for path type
        has_curves = any(c in str(attrs.get('d', '')) for c in ['C', 'c', 'Q', 'q', 'A', 'a'])
        if has_curves:
            return 'curve'
        return 'path'
    return 'unknown'


def extract_shape_features_from_element(elem, tag):
    """Extract features from XML element."""
    attrs = elem.attrib
    
    shape = {
        'shape_type': 'unknown',
        'original_type': tag,
        'x': 0,
        'y': 0,
        'width': 0,
        'height': 0,
        'area': 0,
        'aspect_ratio': 0,
        'perimeter': 0,
        'fill_color': 'black',
        'stroke_color': 'black',
        'stroke_width': 0,
        'is_black': 1,
        'description': 'unknown'
    }
    
    # Extract colors
    fill_color = attrs.get('fill', 'black')
    stroke_color = attrs.get('stroke', 'black')
    stroke_width = int(attrs.get('stroke-width', 0)) if attrs.get('stroke-width') else 0
    
    is_fill_black = fill_color.lower() in ['black', 'none', ''] or str(fill_color).startswith('#000')
    is_stroke_black = stroke_color.lower() in ['black', 'none', ''] or str(stroke_color).startswith('#000')
    
    shape['fill_color'] = fill_color
    shape['stroke_color'] = stroke_color
    shape['stroke_width'] = stroke_width
    shape['is_black'] = int(is_fill_black and is_stroke_black)
    
    # Extract geometry
    coords = []
    x = y = width = height = aspect_ratio = 0
    
    if tag == 'rect':
        x = float(attrs.get('x', 0))
        y = float(attrs.get('y', 0))
        width = float(attrs.get('width', 0))
        height = float(attrs.get('height', 0))
        coords = [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]
    
    elif tag == 'circle':
        cx = float(attrs.get('cx', 0))
        cy = float(attrs.get('cy', 0))
        r = float(attrs.get('r', 0))
        x, y = cx - r, cy - r
        width = height = 2 * r
        coords = [(cx, cy)]
    
    elif tag == 'ellipse':
        cx = float(attrs.get('cx', 0))
        cy = float(attrs.get('cy', 0))
        rx = float(attrs.get('rx', 0))
        ry = float(attrs.get('ry', 0))
        x, y = cx - rx, cy - ry
        width, height = 2 * rx, 2 * ry
        coords = [(cx, cy)]
    
    elif tag == 'path':
        d = attrs.get('d', '')
        coords = extract_coordinates(d)
        if coords:
            x, y, width, height, aspect_ratio = get_bounding_box(coords)
    
    elif tag in ['polyline', 'polygon']:
        points = attrs.get('points', '')
        coords = extract_coordinates(points)
        if coords:
            x, y, width, height, aspect_ratio = get_bounding_box(coords)
    
    elif tag == 'line':
        x1 = float(attrs.get('x1', 0))
        y1 = float(attrs.get('y1', 0))
        x2 = float(attrs.get('x2', 0))
        y2 = float(attrs.get('y2', 0))
        coords = [(x1, y1), (x2, y2)]
        x, y, width, height, aspect_ratio = get_bounding_box(coords)
    
    # Classify shape
    shape_type = classify_shape_type(tag, attrs, coords, width, height, aspect_ratio)
    
    # Calculate perimeter
    perimeter = 0
    if len(coords) > 1:
        for i in range(len(coords) - 1):
            x1, y1 = coords[i]
            x2, y2 = coords[i + 1]
            perimeter += math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    shape.update({
        'shape_type': shape_type,
        'x': int(x),
        'y': int(y),
        'width': int(width),
        'height': int(height),
        'area': int(width * height),
        'aspect_ratio': round(aspect_ratio, 2) if width > 0 and height > 0 else 0,
        'perimeter': int(perimeter),
        'description': f"{shape_type.capitalize()} ({int(width)}x{int(height)})"
    })
    
    return shape

# ============================================================================
# PARSE SVG
# ============================================================================

print(f"\n2. Reading test SVG: {TEST_SVG.name}")
print("-" * 80)

if not TEST_SVG.exists():
    print(f"ERROR: {TEST_SVG} not found")
    exit(1)

# Parse SVG with XML parser
try:
    tree = ET.parse(TEST_SVG)
    root = tree.getroot()
    
    # Handle namespace
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    if root.tag.startswith('{'):
        # Extract namespace from tag
        ns_str = root.tag.split('}')[0] + '}'
        ns = {'svg': ns_str.strip('{}'), '': ns_str.strip('{}') }
    
    print(f"[+] Parsed SVG with {len(root)} root children")
except Exception as e:
    print(f"ERROR: Failed to parse SVG: {e}")
    exit(1)

# Extract all shape elements
all_shapes = []
shape_to_elements = []  # Map shape index to XML elements

def extract_from_elements(elem, parent_idx=None):
    """Recursively extract shapes from elements."""
    tag = elem.tag
    if '}' in tag:
        tag = tag.split('}')[1]
    
    if tag in ['rect', 'circle', 'ellipse', 'path', 'polyline', 'polygon', 'line']:
        shape_features = extract_shape_features_from_element(elem, tag)
        shape_idx = len(all_shapes)
        all_shapes.append(shape_features)
        shape_to_elements.append(elem)
    
    for child in elem:
        extract_from_elements(child)

extract_from_elements(root)

print(f"[+] Extracted {len(all_shapes)} shapes")

# ============================================================================
# PREPARE AND PREDICT
# ============================================================================

print(f"\n3. Preparing data for ML prediction...")
print("-" * 80)

df_test = pd.DataFrame(all_shapes)

# Encode categorical features
for col in ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']:
    if col in df_test.columns and col in label_encoders:
        le = label_encoders[col]
        df_test[col] = df_test[col].apply(
            lambda x: le.transform([str(x)])[0] if str(x) in le.classes_ else 0
        )

X_test = df_test[feature_cols].copy()

# Ensure numeric
for col in X_test.columns:
    X_test[col] = pd.to_numeric(X_test[col], errors='coerce').fillna(0)

# Scale
X_test_scaled = scaler.transform(X_test)

print(f"[+] Scaled features for {len(X_test_scaled)} shapes")

# ============================================================================
# MAKE PREDICTIONS
# ============================================================================

print(f"\n4. Making predictions...")
print("-" * 80)

predictions = model.predict(X_test_scaled)
probabilities = model.predict_proba(X_test_scaled)

remove_count = sum(predictions == 0)
keep_count = sum(predictions == 1)

print(f"[+] Predictions made:")
print(f"    Remove (Class 0): {remove_count} shapes")
print(f"    Keep (Class 1): {keep_count} shapes")

# Get indices to remove
remove_indices = set(np.where(predictions == 0)[0])

# ============================================================================
# FILTER SVG
# ============================================================================

print(f"\n5. Filtering SVG...")
print("-" * 80)

removed = 0

# Remove elements from tree (work backwards to maintain indices)
for idx in sorted(remove_indices, reverse=True):
    if idx < len(shape_to_elements):
        elem = shape_to_elements[idx]
        parent = elem.find('..')  # This doesn't work, use different approach
        
        # Find parent by searching
        for parent_elem in root.iter():
            if elem in parent_elem:
                parent_elem.remove(elem)
                removed += 1
                break

print(f"[+] Removed {removed} shapes")

# Write output SVG
try:
    tree.write(OUTPUT_SVG, encoding='utf-8', xml_declaration=True)
    print(f"[+] Output saved to: {OUTPUT_SVG.name}")
    
    # Validate
    ET.parse(OUTPUT_SVG)
    print(f"[+] Output SVG is valid XML")
except Exception as e:
    print(f"ERROR: {e}")

# ============================================================================
# SUMMARY
# ============================================================================

print(f"\n" + "=" * 80)
print("FILTERING COMPLETE")
print("=" * 80)
print(f"\n[+] Results:")
print(f"    Original shapes: {len(all_shapes)}")
print(f"    Removed: {removed}")
print(f"    Kept: {len(all_shapes) - removed}")
