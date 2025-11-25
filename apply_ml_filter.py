#!/usr/bin/env python3
"""
ML-Based SVG Filtering: Use trained model to remove rectangles/squares

This script:
1. Loads the training data to recreate the scaler and encoders
2. Loads the trained Random Forest model
3. Extracts shape features from test SVG (same as training)
4. Uses ML model to predict which shapes to remove (class 0 = REMOVE, class 1 = KEEP)
5. Removes predicted class 0 shapes while preserving all other content
6. Creates filtered output SVG

IMPORTANT: The model was trained on:
- Class 0 = REMOVE (rectangles and squares)
- Class 1 = KEEP (all other shapes)
"""

import re
import csv
import math
import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier

# ============================================================================
# CONFIGURATION
# ============================================================================

CURRENT_DIR = Path.cwd()
TEST_SVG = CURRENT_DIR / "Training_SVG" / "BLKDIAG3_Frame_anonymized.svg"
OUTPUT_SVG = CURRENT_DIR / "output_1.svg"
TRAINING_CSV = CURRENT_DIR / "training_dataset_annotated.csv"
MODEL_PATH = CURRENT_DIR / "trained_models" / "random_forest_tuned.pkl"

print("=" * 80)
print("ML-BASED SVG FILTERING - Using Trained Model")
print("=" * 80)

# ============================================================================
# LOAD TRAINING DATA & MODEL
# ============================================================================

print("\n1. Loading training data and model...")
print("-" * 80)

# Load training CSV
df_train = pd.read_csv(TRAINING_CSV)
print(f"✓ Loaded training data: {len(df_train)} shapes from {TRAINING_CSV.name}")

# Feature columns (all except ID, filename, class)
feature_cols = [col for col in df_train.columns if col not in 
                ['shape_id', 'svg_file', 'class', 'filename']]
print(f"✓ Feature columns ({len(feature_cols)}): shape_type, original_type, x, y, width, height, area, aspect_ratio, perimeter, fill_color, stroke_color, stroke_width, is_black, description")

# Create label encoders from training data (for categorical features)
label_encoders = {}
df_train_prepared = df_train.copy()

categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']
for col in categorical_cols:
    if col in df_train.columns:
        le = LabelEncoder()
        df_train_prepared[col] = le.fit_transform(df_train[col].astype(str))
        label_encoders[col] = le
        print(f"  - Created encoder for {col}: {len(le.classes_)} unique values")

# Create and fit scaler from training data (on encoded data)
print(f"\n✓ Creating StandardScaler from training data...")
scaler = StandardScaler()
scaler.fit(df_train_prepared[feature_cols])
print(f"  - Fitted scaler on {len(df_train_prepared)} training samples")

# Load the trained Random Forest model
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)
print(f"\n✓ Loaded trained Random Forest model from {MODEL_PATH.name}")
print(f"  - Model info: {model.get_params().get('n_estimators')} trees, max_depth={model.get_params().get('max_depth')}")
print(f"  - Classes: {model.classes_}")

# Show training data class distribution
print(f"\n✓ Training data class distribution:")
print(f"  - Class 0 (REMOVE): {sum(df_train['class']==0):,} shapes (rectangles/squares)")
print(f"  - Class 1 (KEEP):   {sum(df_train['class']==1):,} shapes (other shapes)")

# ============================================================================
# HELPER FUNCTIONS (Same as training dataset generation)
# ============================================================================

def extract_coordinates(path_data):
    """Extract all coordinate pairs from SVG path d attribute."""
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
    """Calculate bounding box from coordinates."""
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


def is_page_rectangle(coords, width, height):
    """Detect page/background rectangles."""
    area = width * height
    aspect_ratio = width / height if height > 0 else 0
    return area > 1000000 and 0.5 <= aspect_ratio <= 2.0


def is_rectangular_path(coords, width, height, aspect_ratio):
    """Detect rectangle from path coordinates."""
    if len(coords) < 3:
        return False
    
    unique_x = len(set(round(c[0], 2) for c in coords))
    unique_y = len(set(round(c[1], 2) for c in coords))
    
    if unique_x == 2 and unique_y == 2:
        return True
    
    if 3 <= len(coords) <= 6 and 0.3 <= aspect_ratio <= 3.3:
        return True
    
    return False


def is_circular_path(coords, aspect_ratio, has_curves, arc_count):
    """Detect circles from geometry."""
    if arc_count >= 4:
        return True
    if 0.8 <= aspect_ratio <= 1.2 and (has_curves or arc_count >= 2):
        return True
    return False


def is_elliptical_path(coords, aspect_ratio, has_curves, arc_count):
    """Detect ellipses."""
    if 0.4 <= aspect_ratio <= 3.0 and (has_curves or arc_count >= 2):
        return True
    return False


def is_polygon_path(coords, num_coords):
    """Detect polygons."""
    return num_coords >= 5


def classify_shape(element_str, element_tag, coords, width, height, aspect_ratio):
    """Classify shape type."""
    
    has_curves = any(c in str(element_str) for c in ['C', 'c', 'Q', 'q', 'A', 'a'])
    arc_count = str(element_str).count('A') + str(element_str).count('a')
    num_coords = len(coords)
    
    if is_page_rectangle(coords, width, height):
        return 'page'
    
    if element_tag == 'rect' or is_rectangular_path(coords, width, height, aspect_ratio):
        if 0.85 <= aspect_ratio <= 1.15:
            return 'square'
        return 'rectangle'
    
    if element_tag == 'circle' or is_circular_path(coords, aspect_ratio, has_curves, arc_count):
        return 'circle'
    
    if element_tag == 'ellipse' or is_elliptical_path(coords, aspect_ratio, has_curves, arc_count):
        return 'ellipse'
    
    if is_polygon_path(coords, num_coords):
        return 'polygon'
    
    if element_tag == 'line' or num_coords == 2:
        return 'line'
    
    if element_tag == 'polyline' or (3 <= num_coords <= 10 and not has_curves):
        return 'polyline'
    
    if has_curves and num_coords <= 5:
        return 'curve'
    
    return 'path'


def calculate_perimeter(coords):
    """Calculate perimeter from coordinate distances."""
    if len(coords) < 2:
        return 0
    
    total = 0
    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        total += math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    return int(total)


def extract_shape_features(element_str, element_tag):
    """Extract features from SVG element (same as training)."""
    
    shape = {
        'shape_type': 'path',
        'original_type': element_tag,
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
    
    # Extract attributes
    attrs = {}
    for match in re.finditer(r'(\w+)=["\']([^"\']*)["\']', element_str):
        attrs[match.group(1)] = match.group(2)
    
    # Parse colors
    fill_color = attrs.get('fill', 'black')
    stroke_color = attrs.get('stroke', 'black')
    stroke_width = int(attrs.get('stroke-width', 0)) if attrs.get('stroke-width') else 0
    
    is_fill_black = fill_color.lower() in ['black', 'none', ''] or fill_color.startswith('#000')
    is_stroke_black = stroke_color.lower() in ['black', 'none', ''] or stroke_color.startswith('#000')
    is_black = is_fill_black and is_stroke_black
    
    shape['fill_color'] = fill_color
    shape['stroke_color'] = stroke_color
    shape['stroke_width'] = stroke_width
    shape['is_black'] = int(is_black)
    
    # Extract geometry
    coords = []
    
    if element_tag == 'rect':
        x = float(attrs.get('x', 0))
        y = float(attrs.get('y', 0))
        width = float(attrs.get('width', 0))
        height = float(attrs.get('height', 0))
        coords = [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]
    
    elif element_tag == 'circle':
        cx = float(attrs.get('cx', 0))
        cy = float(attrs.get('cy', 0))
        r = float(attrs.get('r', 0))
        coords = [(cx, cy)]
        width = height = 2 * r
        x, y = cx - r, cy - r
    
    elif element_tag == 'ellipse':
        cx = float(attrs.get('cx', 0))
        cy = float(attrs.get('cy', 0))
        rx = float(attrs.get('rx', 0))
        ry = float(attrs.get('ry', 0))
        coords = [(cx, cy)]
        width, height = 2 * rx, 2 * ry
        x, y = cx - rx, cy - ry
    
    elif element_tag == 'path':
        d = attrs.get('d', '')
        coords = extract_coordinates(d)
    
    elif element_tag == 'polyline' or element_tag == 'polygon':
        points = attrs.get('points', '')
        coords = extract_coordinates(points)
    
    elif element_tag == 'line':
        x1 = float(attrs.get('x1', 0))
        y1 = float(attrs.get('y1', 0))
        x2 = float(attrs.get('x2', 0))
        y2 = float(attrs.get('y2', 0))
        coords = [(x1, y1), (x2, y2)]
    
    # Calculate bounding box
    if coords:
        x, y, width, height, aspect_ratio = get_bounding_box(coords)
    else:
        width = height = aspect_ratio = 0
    
    # Classify shape
    shape_type = classify_shape(element_str, element_tag, coords, width, height, aspect_ratio)
    
    # Calculate perimeter
    perimeter = calculate_perimeter(coords)
    
    shape.update({
        'shape_type': shape_type,
        'x': int(x),
        'y': int(y),
        'width': int(width),
        'height': int(height),
        'area': int(width * height),
        'aspect_ratio': round(aspect_ratio, 2),
        'perimeter': perimeter,
        'description': f"{shape_type.capitalize()} ({int(width)}x{int(height)})"
    })
    
    return shape


# ============================================================================
# PROCESS TEST SVG
# ============================================================================

print(f"\n2. Reading test SVG: {TEST_SVG.name}")
print("-" * 80)

if not TEST_SVG.exists():
    print(f"⚠️  ERROR: {TEST_SVG} not found")
    exit(1)

with open(TEST_SVG, 'r', encoding='utf-8') as f:
    svg_content = f.read()

# Extract all shapes from SVG
shape_patterns = {
    'rect': r'<rect[^>]*>',
    'circle': r'<circle[^>]*>',
    'ellipse': r'<ellipse[^>]*>',
    'path': r'<path[^>]*>',
    'polyline': r'<polyline[^>]*>',
    'polygon': r'<polygon[^>]*>',
    'line': r'<line[^>]*>',
}

all_shapes = []
shape_elements = []

for element_tag, pattern in shape_patterns.items():
    for match in re.finditer(pattern, svg_content):
        element_str = match.group(0)
        shape_features = extract_shape_features(element_str, element_tag)
        
        all_shapes.append(shape_features)
        shape_elements.append({
            'element': element_str,
            'start': match.start(),
            'end': match.end(),
            'tag': element_tag
        })

print(f"✓ Extracted {len(all_shapes)} shapes from SVG")

# ============================================================================
# PREPARE DATA FOR PREDICTION
# ============================================================================

print(f"\n3. Preparing data for ML prediction...")
print("-" * 80)

# Convert to DataFrame
df_test = pd.DataFrame(all_shapes)
print(f"✓ Created DataFrame with {len(df_test)} shapes")

# Encode categorical features (same as training)
for col in ['shape_type', 'original_type', 'fill_color', 'stroke_color', 'description']:
    if col in df_test.columns and col in label_encoders:
        le = label_encoders[col]
        # Handle unknown values
        df_test[col] = df_test[col].apply(
            lambda x: le.transform([str(x)])[0] if str(x) in le.classes_ else 0
        )
        print(f"  - Encoded {col}")

# Select features in same order as training
X_test = df_test[feature_cols].copy()

# Ensure all columns are numeric
for col in X_test.columns:
    X_test[col] = pd.to_numeric(X_test[col], errors='coerce').fillna(0)

# Scale features using fitted scaler
X_test_scaled = scaler.transform(X_test)

print(f"✓ Scaled features for {len(X_test_scaled)} shapes")

# ============================================================================
# MAKE PREDICTIONS
# ============================================================================

print(f"\n4. Making predictions with trained model...")
print("-" * 80)

# Ensure feature order matches training
X_test_df = pd.DataFrame(X_test_scaled, columns=feature_cols)

predictions = model.predict(X_test_df)
probabilities = model.predict_proba(X_test_df)

# Class 0 = REMOVE (rectangle/square)
# Class 1 = KEEP (other shapes)

remove_count = sum(predictions == 0)
keep_count = sum(predictions == 1)

print(f"✓ Predictions made:")
print(f"  - Remove (Class 0): {remove_count} shapes")
print(f"  - Keep (Class 1): {keep_count} shapes")

# Get indices of shapes to remove
remove_indices = set(np.where(predictions == 0)[0])

print(f"\nShapes to REMOVE (Rectangles/Squares):")
for idx in sorted(remove_indices)[:10]:
    shape = all_shapes[idx]
    prob = probabilities[idx][0]
    print(f"  - {shape['shape_type'].upper()}: {shape['width']}x{shape['height']}, confidence={prob:.2%}")

if len(remove_indices) > 10:
    print(f"  ... and {len(remove_indices) - 10} more")

# ============================================================================
# FILTER SVG
# ============================================================================

print(f"\n5. Filtering SVG...")
print("-" * 80)

# Parse SVG properly using regex to find complete elements
filtered_svg = svg_content
removed = 0

# Build list of (start, end, idx) tuples sorted by position
removals = []
for idx in remove_indices:
    if idx < len(shape_elements):
        elem = shape_elements[idx]
        removals.append((elem['start'], elem['end'], idx))

# Sort by start position in reverse order (so we remove from end to start)
removals.sort(key=lambda x: x[0], reverse=True)

# Remove elements from end to start to maintain valid positions
for start, end, idx in removals:
    # Find actual start of element tag
    actual_start = start
    actual_end = end
    
    # Make sure we have valid positions
    if 0 <= actual_start < len(filtered_svg) and actual_end <= len(filtered_svg):
        filtered_svg = filtered_svg[:actual_start] + filtered_svg[actual_end:]
        removed += 1

print(f"✓ Removed {removed} shapes")

# Verify the output SVG is valid XML
try:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(filtered_svg)
    print(f"✓ Output SVG is valid XML")
except Exception as e:
    print(f"⚠️  Warning: SVG parsing error: {str(e)[:100]}")

# Write output
with open(OUTPUT_SVG, 'w', encoding='utf-8') as f:
    f.write(filtered_svg)

print(f"\n" + "=" * 80)
print("FILTERING COMPLETE")
print("=" * 80)
print(f"\n✓ Output saved to: {OUTPUT_SVG.name}")
print(f"  Original shapes: {len(all_shapes)}")
print(f"  Removed (REMOVE class): {removed}")
print(f"  Kept: {len(all_shapes) - removed}")
print(f"  File size: {len(filtered_svg):,} bytes")
