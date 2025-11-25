"""
Logic SVG Shape Feature Extraction for ML Training Dataset
Extracts geometric and structural features for shape classification model
Designed for black shape detection (KEEP/REMOVE classification)
"""

import os
import csv
import re
import math
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET

def extract_svg_shapes(svg_path):
    """
    Extract individual shapes and their features from SVG file
    Focus: Black shapes that should be kept, colored shapes that should be removed
    """
    shapes_data = []
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Find all rect elements
        rect_pattern = r'<rect[^>]*?(?:width|height|x|y)[^>]*?/?>'
        for match in re.finditer(rect_pattern, content, re.IGNORECASE):
            rect_str = match.group(0)
            shape_data = parse_shape_attributes(rect_str, 'rectangle')
            if shape_data:
                shapes_data.append(shape_data)
        
        # Find all circle elements
        circle_pattern = r'<circle[^>]*/?>'
        for match in re.finditer(circle_pattern, content, re.IGNORECASE):
            circle_str = match.group(0)
            shape_data = parse_shape_attributes(circle_str, 'circle')
            if shape_data:
                shapes_data.append(shape_data)
        
        # Find all ellipse elements
        ellipse_pattern = r'<ellipse[^>]*/?>'
        for match in re.finditer(ellipse_pattern, content, re.IGNORECASE):
            ellipse_str = match.group(0)
            shape_data = parse_shape_attributes(ellipse_str, 'ellipse')
            if shape_data:
                shapes_data.append(shape_data)
        
        # Find all path elements
        path_pattern = r'<path[^>]*/?>'
        for match in re.finditer(path_pattern, content, re.IGNORECASE):
            path_str = match.group(0)
            shape_data = parse_shape_attributes(path_str, 'path')
            if shape_data:
                shapes_data.append(shape_data)
        
        # Find all line elements
        line_pattern = r'<line[^>]*/?>'
        for match in re.finditer(line_pattern, content, re.IGNORECASE):
            line_str = match.group(0)
            shape_data = parse_shape_attributes(line_str, 'line')
            if shape_data:
                shapes_data.append(shape_data)
        
        # Find all polygon elements
        polygon_pattern = r'<polygon[^>]*/?>'
        for match in re.finditer(polygon_pattern, content, re.IGNORECASE):
            polygon_str = match.group(0)
            shape_data = parse_shape_attributes(polygon_str, 'polygon')
            if shape_data:
                shapes_data.append(shape_data)
    
    except Exception as e:
        print(f"Error parsing {os.path.basename(svg_path)}: {e}")
    
    return shapes_data

def parse_shape_attributes(shape_str, shape_type):
    """Parse SVG shape element and extract features"""
    attrs = {}
    
    # Extract key attributes
    for attr in ['x', 'y', 'width', 'height', 'r', 'rx', 'ry', 'cx', 'cy', 'x1', 'y1', 'x2', 'y2', 'stroke', 'fill']:
        match = re.search(rf'{attr}\s*=\s*["\']([^"\']*)["\']', shape_str, re.IGNORECASE)
        if match:
            try:
                attrs[attr] = float(match.group(1))
            except:
                attrs[attr] = match.group(1)
    
    # Determine if shape should be kept (black) or removed (colored)
    fill = attrs.get('fill', 'none').lower()
    stroke = attrs.get('stroke', 'none').lower()
    
    # Detect color (black shapes are kept, colored shapes removed)
    is_black = determine_color(fill, stroke)
    class_label = 0 if is_black else 1  # 0=KEEP (black), 1=REMOVE (colored)
    
    # Calculate dimensions based on shape type
    if shape_type == 'rectangle':
        width = attrs.get('width', 10)
        height = attrs.get('height', 10)
        area = width * height
        is_line_like = 0
        is_box_like = 1
    
    elif shape_type == 'circle':
        r = attrs.get('r', 5)
        width = height = 2 * r
        area = math.pi * r * r
        is_line_like = 0
        is_box_like = 0
    
    elif shape_type == 'ellipse':
        rx = attrs.get('rx', 5)
        ry = attrs.get('ry', 5)
        width = 2 * rx
        height = 2 * ry
        area = math.pi * rx * ry
        is_line_like = 0
        is_box_like = 0
    
    elif shape_type == 'line':
        x1, y1 = attrs.get('x1', 0), attrs.get('y1', 0)
        x2, y2 = attrs.get('x2', 0), attrs.get('y2', 0)
        width = abs(x2 - x1)
        height = abs(y2 - y1)
        area = max(width, height)
        is_line_like = 1
        is_box_like = 0
    
    elif shape_type == 'polygon':
        # Simplified: assume small polygon
        width = height = 20
        area = 400
        is_line_like = 0
        is_box_like = 0
    
    else:  # path
        # Simplified: estimate from bounding box
        width = height = 30
        area = 900
        is_line_like = 0
        is_box_like = 0
    
    # Calculate geometric features
    aspect_ratio = max(width, height) / max(min(width, height), 1) if width > 0 and height > 0 else 1
    normalized_area = area / 700  # median area baseline
    size_category = categorize_size(area)
    
    return {
        'shape_type': shape_type,
        'width': width,
        'height': height,
        'area': area,
        'aspect_ratio': aspect_ratio,
        'normalized_area': normalized_area,
        'is_line_like': is_line_like,
        'is_box_like': is_box_like,
        'size_category': size_category,
        'fill_color': fill,
        'stroke_color': stroke,
        'is_black': is_black,
        'class': class_label
    }

def determine_color(fill, stroke):
    """
    Determine if shape is black (should be KEPT)
    Black shapes: fill or stroke contains 'black', '#000', 'rgb(0,0,0)'
    """
    black_keywords = ['black', '#000000', '#000', 'rgb(0,0,0)']
    
    for keyword in black_keywords:
        if keyword in fill.lower() or keyword in stroke.lower():
            return True
    
    # If not explicitly colored, assume black (keep)
    if fill.lower() in ['none', ''] and stroke.lower() in ['none', '']:
        return True
    
    return False

def categorize_size(area):
    """Categorize shape by area"""
    if area < 100:
        return 'tiny'
    elif area < 500:
        return 'small'
    elif area < 2000:
        return 'medium'
    elif area < 5000:
        return 'large'
    else:
        return 'very_large'

def create_training_dataset(base_path):
    """
    Create complete training dataset from Logic SVG files
    """
    all_records = []
    
    categories = {'Easy': 'easy', 'Medium': 'medium', 'Hard': 'hard'}
    base_dir = Path(base_path)
    
    # Process Logic files (primary training data)
    logic_files_found = []
    
    for folder_name, difficulty in categories.items():
        folder_path = base_dir / folder_name
        
        if not folder_path.exists():
            continue
        
        svg_files = sorted(folder_path.glob('*.svg'))
        
        for svg_file in svg_files:
            if 'logic' in svg_file.name.lower():
                logic_files_found.append((svg_file, difficulty, folder_name))
    
    print(f"🎯 Found {len(logic_files_found)} Logic SVG files for shape extraction\n")
    print(f"🔍 Extracting shapes from Logic files...\n")
    
    shape_id_counter = 1
    
    for idx, (svg_file, difficulty, folder_name) in enumerate(logic_files_found, 1):
        print(f"  [{idx}/{len(logic_files_found)}] Processing: {svg_file.name}")
        
        shapes = extract_svg_shapes(svg_file)
        
        for shape in shapes:
            record = {
                'shape_id': f"SHAPE_{shape_id_counter:06d}",
                'svg_file': svg_file.name,
                'filename': svg_file.name,
                'difficulty': difficulty,
                'category': folder_name,
                'shape_type': shape['shape_type'],
                'width': round(shape['width'], 2),
                'height': round(shape['height'], 2),
                'area': round(shape['area'], 2),
                'aspect_ratio': round(shape['aspect_ratio'], 4),
                'normalized_area': round(shape['normalized_area'], 4),
                'is_line_like': shape['is_line_like'],
                'is_box_like': shape['is_box_like'],
                'size_category': shape['size_category'],
                'fill_color': shape['fill_color'],
                'stroke_color': shape['stroke_color'],
                'is_black_shape': 1 if shape['is_black'] else 0,
                'class': shape['class']  # 0=KEEP (black), 1=REMOVE (colored)
            }
            
            all_records.append(record)
            shape_id_counter += 1
    
    return all_records

def save_training_dataset(records, output_csv):
    """Save training dataset to CSV"""
    if not records:
        print("No shapes found to create dataset")
        return
    
    fieldnames = [
        'shape_id',
        'svg_file',
        'filename',
        'difficulty',
        'category',
        'shape_type',
        'width',
        'height',
        'area',
        'aspect_ratio',
        'normalized_area',
        'is_line_like',
        'is_box_like',
        'size_category',
        'fill_color',
        'stroke_color',
        'is_black_shape',
        'class'
    ]
    
    with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    
    print(f"\n✅ Created: {os.path.basename(output_csv)}")
    print(f"📊 Total shapes extracted: {len(records)}")
    
    # Statistics
    keep_count = sum(1 for r in records if r['class'] == 0)
    remove_count = sum(1 for r in records if r['class'] == 1)
    
    print(f"\n📈 Class Distribution:")
    print(f"  KEEP (Black shapes):    {keep_count} shapes ({keep_count/len(records)*100:.1f}%)")
    print(f"  REMOVE (Colored shapes): {remove_count} shapes ({remove_count/len(records)*100:.1f}%)")
    
    # Shape type distribution
    print(f"\n🎨 Shape Types Found:")
    shape_types = {}
    for r in records:
        shape_type = r['shape_type']
        shape_types[shape_type] = shape_types.get(shape_type, 0) + 1
    
    for shape_type, count in sorted(shape_types.items()):
        print(f"  {shape_type.capitalize()}: {count} shapes")
    
    # Size category distribution
    print(f"\n📏 Size Category Distribution:")
    size_cats = {}
    for r in records:
        size_cat = r['size_category']
        size_cats[size_cat] = size_cats.get(size_cat, 0) + 1
    
    for size_cat in ['tiny', 'small', 'medium', 'large', 'very_large']:
        if size_cat in size_cats:
            print(f"  {size_cat.capitalize()}: {size_cats[size_cat]} shapes")

def main():
    base_path = os.path.join(os.getcwd(), 'Name changed')  # Use current directory
    output_csv = os.path.join(os.getcwd(), 'training_dataset.csv')  # Save in current directory
    
    print("=" * 80)
    print("🎯 LOGIC SVG SHAPE FEATURE EXTRACTION FOR ML TRAINING")
    print("=" * 80)
    print("Objective: Extract shapes to make them black")
    print("Task: Classify shapes as KEEP (black) or REMOVE (colored)\n")
    
    # Extract shapes
    records = create_training_dataset(base_path)
    
    # Save dataset
    if records:
        save_training_dataset(records, output_csv)
        print(f"\n✨ Training dataset ready for XML_Converter.ipynb!")
    else:
        print("❌ No shapes found")

if __name__ == '__main__':
    main()
