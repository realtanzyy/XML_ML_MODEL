"""
ML-based SVG filtering using lxml with recovery mode for corrupted SVG files
Removes shapes predicted as class 0 (rectangles/squares) while preserving class 1 shapes
"""

import pickle
import pandas as pd
import numpy as np
from lxml import etree
import os

# Configuration
TEST_SVG = "Training_SVG/BLKDIAG3_Frame_anonymized.svg"
MODEL_PATH = "trained_models/random_forest_tuned.pkl"
OUTPUT_SVG = "output_1.svg"

# Load the trained model
print("Loading trained Random Forest model...")
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)

print(f"Model classes: {model.classes_}")
print(f"Model features expected: {model.n_features_in_}")

# Load training dataset to get feature names
print("Loading training dataset for feature names...")
df_train = pd.read_csv("training_dataset_annotated.csv")
feature_cols = [col for col in df_train.columns if col != 'label']
print(f"Feature columns ({len(feature_cols)}): {feature_cols[:5]}...")

# Parse SVG with recovery mode to handle corrupted files
print(f"Parsing SVG file: {TEST_SVG}")
try:
    # Try standard parsing first
    tree = etree.parse(TEST_SVG)
    print("✓ SVG parsed successfully with standard parser")
except Exception as e:
    print(f"Standard parser failed: {e}")
    print("Attempting recovery mode...")
    try:
        # Use recovery parser for corrupted XML
        parser = etree.XMLParser(recover=True, remove_blank_text=False)
        tree = etree.parse(TEST_SVG, parser=parser)
        print("✓ SVG parsed successfully with recovery mode")
    except Exception as e2:
        print(f"Recovery parser also failed: {e2}")
        print("Trying lxml HTML parser as last resort...")
        from lxml import html
        with open(TEST_SVG, 'rb') as f:
            content = f.read()
        tree = html.fromstring(content)
        print("✓ SVG parsed using HTML parser")

root = tree.getroot()

# Define SVG namespace
ns = {'svg': 'http://www.w3.org/2000/svg'}

# Extract all shape elements
print("Extracting shape elements...")
shape_elements = []

# Get all potential shape elements (rect, circle, ellipse, path, polygon, polyline, line)
shape_tags = ['rect', 'circle', 'ellipse', 'path', 'polygon', 'polyline', 'line']

for tag in shape_tags:
    # Try with namespace
    elements = root.findall(f".//svg:{tag}", ns)
    if not elements:
        # Try without namespace
        elements = root.findall(f".//{tag}")
    shape_elements.extend([(elem, tag) for elem in elements])

print(f"Found {len(shape_elements)} shape elements")

# Also find text elements and page elements (we want to keep these)
text_elements = root.findall(".//text") + root.findall(".//svg:text", ns)
page_elements = root.findall(".//page") + root.findall(".//svg:page", ns)

print(f"Found {len(text_elements)} text elements (will be kept)")
print(f"Found {len(page_elements)} page elements (will be kept)")

# Extract features for each shape
print("Extracting features for ML prediction...")
features_data = []
element_data = []

for elem, tag in shape_elements:
    try:
        # Extract geometry
        x = float(elem.get('x', 0))
        y = float(elem.get('y', 0))
        width = float(elem.get('width', 0))
        height = float(elem.get('height', 0))
        
        # Handle circle/ellipse dimensions
        if tag == 'circle':
            r = float(elem.get('r', 0))
            width = height = 2 * r
        elif tag == 'ellipse':
            rx = float(elem.get('rx', 0))
            ry = float(elem.get('ry', 0))
            width = 2 * rx
            height = 2 * ry
        
        # Skip empty shapes
        if width == 0 and height == 0:
            continue
        
        # Calculate derived features
        area = width * height
        aspect_ratio = width / height if height > 0 else 1.0
        perimeter = 2 * (width + height)
        
        # Extract visual attributes
        fill_color = elem.get('fill', 'none')
        stroke_color = elem.get('stroke', 'none')
        stroke_width = float(elem.get('stroke-width', 0))
        description = elem.get('desc', '')
        
        # Determine is_black
        is_black = 1 if (fill_color == '#000000' or stroke_color == '#000000') else 0
        
        # Map to original_type (rect or path)
        original_type = 'rect' if tag == 'rect' else 'path'
        
        # Determine shape_type
        shape_type = tag
        
        # Create feature row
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
        element_data.append((elem, tag, shape_type))
        
    except Exception as e:
        print(f"  Warning: Could not extract features from {tag} element: {e}")
        continue

print(f"Successfully extracted features from {len(features_data)} elements")

# Convert to DataFrame for consistent feature encoding
df_features = pd.DataFrame(features_data)

# Encode categorical features to match training data
# Use category codes for consistency with training
categorical_cols = ['shape_type', 'original_type', 'fill_color', 'stroke_color']

for col in categorical_cols:
    # Get unique values from training data
    train_categories = df_train[col].unique()
    # Create mapping
    cat_map = {cat: idx for idx, cat in enumerate(train_categories)}
    # Apply mapping, with unknown values getting a default code
    df_features[col] = df_features[col].map(lambda x: cat_map.get(x, -1))

# Handle description separately (keep as category codes)
train_descriptions = df_train['description'].unique()
desc_map = {desc: idx for idx, desc in enumerate(train_descriptions)}
df_features['description'] = df_features['description'].map(lambda x: desc_map.get(x, 0))

# Prepare features in correct order
X_predict = df_features[feature_cols].values

print(f"Feature matrix shape: {X_predict.shape}")
print(f"Feature matrix sample (first element): {X_predict[0] if len(X_predict) > 0 else 'None'}")

# Make predictions
print("Making ML predictions...")
predictions = model.predict(X_predict)

# Count predictions
unique, counts = np.unique(predictions, return_counts=True)
print(f"Prediction distribution:")
for label, count in zip(unique, counts):
    action = "REMOVE" if label == 0 else "KEEP"
    print(f"  Class {label} ({action}): {count} shapes")

# Identify elements to remove (class 0 = rectangles/squares to remove)
indices_to_remove = np.where(predictions == 0)[0]
print(f"\nWill remove {len(indices_to_remove)} shapes (class 0)")
print(f"Will keep {len(predictions) - len(indices_to_remove)} shapes (class 1)")

# Remove elements in reverse order to maintain index stability
print("Removing predicted shapes...")
for idx in sorted(indices_to_remove, reverse=True):
    elem, tag, shape_type = element_data[idx]
    parent = elem.getparent()
    if parent is not None:
        parent.remove(elem)

print(f"Removed {len(indices_to_remove)} elements")

# Write output SVG
print(f"Writing output to {OUTPUT_SVG}...")
try:
    # Write with proper XML declaration
    output_content = etree.tostring(
        root, 
        pretty_print=True, 
        xml_declaration=True, 
        encoding='UTF-8'
    )
    
    with open(OUTPUT_SVG, 'wb') as f:
        f.write(output_content)
    
    print(f"✓ Output written successfully")
    print(f"✓ Output file size: {os.path.getsize(OUTPUT_SVG)} bytes")
    
    # Validate output
    print("Validating output SVG...")
    test_tree = etree.parse(OUTPUT_SVG)
    print("✓ Output SVG is valid XML")
    
    # Count remaining elements
    remaining_shapes = 0
    for tag in shape_tags:
        remaining_shapes += len(test_tree.getroot().findall(f".//{tag}"))
    
    print(f"✓ Output contains {remaining_shapes} remaining shape elements")
    
except Exception as e:
    print(f"✗ Error writing output: {e}")
    raise

print("\n=== SUMMARY ===")
print(f"Input SVG: {TEST_SVG}")
print(f"Output SVG: {OUTPUT_SVG}")
print(f"Total shapes processed: {len(features_data)}")
print(f"Shapes removed (class 0 - rectangles/squares): {len(indices_to_remove)}")
print(f"Shapes kept (class 1 - other content): {len(predictions) - len(indices_to_remove)}")
print("Success!")
