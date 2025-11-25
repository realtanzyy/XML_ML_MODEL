"""
ML-based SVG filtering using lxml
Removes shapes predicted as class 0 (rectangles/squares) while preserving class 1 shapes
Uses the cleaned SVG file with proper encoding
"""

import pickle
import pandas as pd
import numpy as np
from lxml import etree
import os

# Configuration
TEST_SVG = "Training_SVG/BLKDIAG3_Frame_clean.svg"
MODEL_PATH = "trained_models/random_forest_tuned.pkl"
OUTPUT_SVG = "output_1.svg"

# Load the trained model
print("Loading trained Random Forest model...")
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)

print(f"Model classes: {model.classes_}")
print(f"Model features expected: {model.n_features_in_}")

# Load training dataset to get feature names and encodings
print("Loading training dataset for feature encodings...")
df_train = pd.read_csv("training_dataset_annotated.csv")

# Get feature columns (exclude label and metadata)
feature_cols = [col for col in df_train.columns 
                if col not in ['shape_id', 'svg_file', 'filename', 'label']]
print(f"Feature columns ({len(feature_cols)}): {feature_cols}")

# Get category encodings from training data
shape_type_map = {cat: idx for idx, cat in enumerate(df_train['shape_type'].unique())}
original_type_map = {cat: idx for idx, cat in enumerate(df_train['original_type'].unique())}
fill_color_map = {cat: idx for idx, cat in enumerate(df_train['fill_color'].unique())}
stroke_color_map = {cat: idx for idx, cat in enumerate(df_train['stroke_color'].unique())}
description_map = {cat: idx for idx, cat in enumerate(df_train['description'].unique())}

print(f"Encoding mappings created")
print(f"  Shape types: {len(shape_type_map)} categories")
print(f"  Fill colors: {len(fill_color_map)} categories")
print(f"  Descriptions: {len(description_map)} categories")

# Parse SVG
print(f"\nParsing SVG file: {TEST_SVG}")
tree = etree.parse(TEST_SVG)
root = tree.getroot()
print(f"✓ SVG parsed successfully")

# Define SVG namespace
ns = {'svg': 'http://www.w3.org/2000/svg'}

# Extract all shape elements
print("Extracting shape elements...")
shape_elements = []
shape_tags = ['rect', 'circle', 'ellipse', 'path', 'polygon', 'polyline', 'line']

for tag in shape_tags:
    # Try with namespace first
    elements = root.findall(f".//svg:{tag}", ns)
    if not elements:
        # Try without namespace
        elements = root.findall(f".//{tag}")
    shape_elements.extend([(elem, tag) for elem in elements])

print(f"Found {len(shape_elements)} shape elements total")
print(f"  Breakdown: ", end='')
for tag in shape_tags:
    count = len([e for e, t in shape_elements if t == tag])
    if count > 0:
        print(f"{tag}={count}, ", end='')
print()

# Extract features for each shape
print("\nExtracting features for ML prediction...")
features_data = []
element_data = []
skipped = 0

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
            skipped += 1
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
        
        # Map to original_type
        original_type = 'rect' if tag == 'rect' else 'path'
        
        # Encode categorical features using training data mappings
        shape_type_encoded = shape_type_map.get(tag, 0)
        original_type_encoded = original_type_map.get(original_type, 0)
        fill_color_encoded = fill_color_map.get(fill_color, 0)
        stroke_color_encoded = stroke_color_map.get(stroke_color, 0)
        description_encoded = description_map.get(description, 0)
        
        # Create feature row in correct order
        feature_row = {
            'shape_type': shape_type_encoded,
            'original_type': original_type_encoded,
            'x': x,
            'y': y,
            'width': width,
            'height': height,
            'area': area,
            'aspect_ratio': aspect_ratio,
            'perimeter': perimeter,
            'fill_color': fill_color_encoded,
            'stroke_color': stroke_color_encoded,
            'stroke_width': stroke_width,
            'is_black': is_black,
            'description': description_encoded
        }
        
        features_data.append(feature_row)
        element_data.append((elem, tag))
        
    except Exception as e:
        print(f"  Warning: Could not extract features from {tag} element: {e}")
        skipped += 1
        continue

print(f"✓ Successfully extracted features from {len(features_data)} elements")
if skipped > 0:
    print(f"  (Skipped {skipped} empty shapes)")

# Prepare features in correct order for prediction
df_features = pd.DataFrame(features_data)
X_predict = df_features[feature_cols].values

print(f"\nFeature matrix shape: {X_predict.shape}")

# Make predictions
print("Making ML predictions with trained Random Forest...")
predictions = model.predict(X_predict)

# Count predictions
unique, counts = np.unique(predictions, return_counts=True)
print(f"\nPrediction distribution:")
for label, count in zip(unique, counts):
    action = "REMOVE (rectangles/squares)" if label == 0 else "KEEP (important content)"
    print(f"  Class {label} - {action}: {count} shapes")

# Identify elements to remove (class 0)
indices_to_remove = np.where(predictions == 0)[0]
print(f"\n>>> Will REMOVE {len(indices_to_remove)} shapes (predicted as rectangles/squares)")
print(f">>> Will KEEP {len(predictions) - len(indices_to_remove)} shapes (predicted as important content)")

# Remove elements in reverse order to maintain index stability
print("\nRemoving predicted shapes...")
removed_count = 0
for idx in sorted(indices_to_remove, reverse=True):
    elem, tag = element_data[idx]
    parent = elem.getparent()
    if parent is not None:
        parent.remove(elem)
        removed_count += 1

print(f"✓ Successfully removed {removed_count} elements")

# Write output SVG with proper formatting
print(f"\nWriting output to {OUTPUT_SVG}...")
try:
    output_content = etree.tostring(
        root, 
        pretty_print=False,  # Don't pretty print to preserve structure
        xml_declaration=True, 
        encoding='UTF-8'
    )
    
    with open(OUTPUT_SVG, 'wb') as f:
        f.write(output_content)
    
    output_size = os.path.getsize(OUTPUT_SVG)
    print(f"✓ Output written successfully")
    print(f"  Output file: {OUTPUT_SVG}")
    print(f"  Output size: {output_size:,} bytes")
    
    # Validate output
    print("\nValidating output SVG...")
    test_tree = etree.parse(OUTPUT_SVG)
    test_root = test_tree.getroot()
    print("✓ Output SVG is valid XML and parses correctly")
    
    # Count remaining elements
    remaining_shapes = 0
    remaining_by_type = {}
    for tag in shape_tags:
        count = len(test_root.findall(f".//{tag}")) + len(test_root.findall(f".//svg:{tag}", ns))
        remaining_shapes += count
        if count > 0:
            remaining_by_type[tag] = count
    
    print(f"✓ Output contains {remaining_shapes} remaining shape elements:")
    for tag, count in remaining_by_type.items():
        print(f"    {tag}: {count}")
    
except Exception as e:
    print(f"✗ Error writing output: {e}")
    import traceback
    traceback.print_exc()
    raise

print("\n" + "="*60)
print("SUCCESS - ML-BASED SVG FILTERING COMPLETE")
print("="*60)
print(f"Input file:  {TEST_SVG}")
print(f"Output file: {OUTPUT_SVG}")
print(f"Model:       Random Forest (trained on {len(df_train)} labeled shapes)")
print(f"\nResults:")
print(f"  Total shapes analyzed:     {len(features_data)}")
print(f"  Shapes removed (class 0):  {len(indices_to_remove)} (rectangles/squares)")
print(f"  Shapes kept (class 1):     {len(predictions) - len(indices_to_remove)} (important content)")
print(f"\nThe filtered SVG is ready for use!")
