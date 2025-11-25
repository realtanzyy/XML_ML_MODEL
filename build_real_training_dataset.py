"""
Build Real Training Dataset from Training_SVG folder
Extracts shapes with proper color detection and classification
Labels: 0=KEEP (black), 1=REMOVE (colored)
"""

import os
import csv
import re
import math
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET

def parse_svg_color(color_str):
    """Parse color string and determine if it's black or colored"""
    if not color_str:
        return None, None
    
    color_str = color_str.lower().strip()
    
    # None/transparent
    if color_str in ['none', 'transparent', '']:
        return None, None
    
    # Black variations
    if color_str in ['black', '#000', '#000000', 'rgb(0,0,0)', 'rgb(0, 0, 0)']:
        return True, 'black'
    
    # Hex color
    if color_str.startswith('#'):
        try:
            hex_val = color_str.lstrip('#')
            if len(hex_val) == 6:
                r, g, b = int(hex_val[0:2], 16), int(hex_val[2:4], 16), int(hex_val[4:6], 16)
                is_black = (r < 50 and g < 50 and b < 50)
                return is_black, f'#{hex_val}'
            elif len(hex_val) == 3:
                r = int(hex_val[0] * 2, 16)
                g = int(hex_val[1] * 2, 16)
                b = int(hex_val[2] * 2, 16)
                is_black = (r < 50 and g < 50 and b < 50)
                return is_black, color_str
        except:
            pass
    
    # RGB color
    if 'rgb' in color_str:
        try:
            nums = re.findall(r'(\d+)', color_str)
            if len(nums) >= 3:
                r, g, b = int(nums[0]), int(nums[1]), int(nums[2])
                is_black = (r < 50 and g < 50 and b < 50)
                return is_black, f'rgb({r},{g},{b})'
        except:
            pass
    
    # Named colors - classify as colored (not black)
    return False, color_str


def detect_path_shape_type(path_data):
    """Detect shape type from path data string
    
    Returns: 'line', 'rectangle', 'circle', 'ellipse', 'polygon', 'curve', etc.
    """
    if not path_data:
        return 'path'
    
    # Count path commands
    commands = re.findall(r'[MmLlHhVvCcSsQqTtAaZz]', path_data)
    
    # Count coordinate groups
    coords = re.findall(r'[-+]?\d*\.?\d+', path_data)
    num_coords = len(coords)
    
    # Simple line: M x1 y1 L x2 y2
    if 'M' in path_data and path_data.count('L') == 1 and 'Z' not in path_data:
        return 'line'
    
    # Rectangle detection: 4 points forming a rectangle (L commands)
    l_count = path_data.count('L')
    if l_count == 3 and 'Z' in path_data and num_coords <= 10:
        return 'rectangle'
    
    # Circle/Ellipse detection: arc commands (A)
    if 'A' in path_data:
        # Count number of arc commands
        arc_count = path_data.count('A')
        if arc_count >= 2:
            return 'circle' if arc_count == 4 else 'ellipse'
    
    # Polygon detection: multiple line segments
    if l_count >= 4 and 'Z' in path_data:
        return 'polygon'
    
    # Curve detection: quadratic/cubic bezier
    if 'C' in path_data or 'Q' in path_data:
        return 'curve'
    
    # Default to generic path
    return 'path'


def extract_path_dimensions(path_data):
    """Extract bounding box dimensions from path data"""
    if not path_data:
        return 0, 0, 0, 0, 0, 0  # x, y, width, height, area, aspect_ratio
    
    try:
        # Extract all coordinates from path data
        coords = re.findall(r'[-+]?\d*\.?\d+', path_data)
        if len(coords) < 2:
            return 0, 0, 0, 0, 0, 0
        
        # Convert to floats
        coords = [float(c) for c in coords]
        
        # Get bounding box
        x_coords = coords[0::2]  # Even indices
        y_coords = coords[1::2]  # Odd indices
        
        if not x_coords or not y_coords:
            return 0, 0, 0, 0, 0, 0
        
        min_x = min(x_coords)
        max_x = max(x_coords)
        min_y = min(y_coords)
        max_y = max(y_coords)
        
        width = max(0, int(max_x - min_x))
        height = max(0, int(max_y - min_y))
        area = width * height if width > 0 and height > 0 else 0
        aspect_ratio = width / height if height > 0 else 1.0
        
        return int(min_x), int(min_y), width, height, area, aspect_ratio
    except:
        return 0, 0, 0, 0, 0, 0


def extract_shape_features(element_str, element_type, svg_viewbox=(800, 600)):
    """Extract features from shape element"""
    features = {
        'shape_type': element_type,
        'width': 0,
        'height': 0,
        'area': 0,
        'aspect_ratio': 1.0,
        'fill_color': None,
        'stroke_color': None,
        'is_black_shape': None,
        'x': 0,
        'y': 0,
    }
    
    try:
        # For path and polyline elements, extract path data
        if element_type.lower() in ['path', 'polyline']:
            d_match = re.search(r'd\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
            if d_match:
                path_data = d_match.group(1)
                # Detect shape type from path data
                features['shape_type'] = detect_path_shape_type(path_data)
                # Extract dimensions from path
                x, y, width, height, area, aspect_ratio = extract_path_dimensions(path_data)
                features['x'] = x
                features['y'] = y
                features['width'] = width
                features['height'] = height
                features['area'] = area
                features['aspect_ratio'] = aspect_ratio
            else:
                return features
        else:
            # Standard shape parsing (rect, circle, etc.)
            # Parse x, y, width, height
            x_match = re.search(r'x\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            y_match = re.search(r'y\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            w_match = re.search(r'width\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            h_match = re.search(r'height\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            
            if w_match:
                features['width'] = int(float(w_match.group(1)))
            if h_match:
                features['height'] = int(float(h_match.group(1)))
            if x_match:
                features['x'] = int(float(x_match.group(1)))
            if y_match:
                features['y'] = int(float(y_match.group(1)))
            
            # For circles/ellipses
            r_match = re.search(r'r\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            rx_match = re.search(r'rx\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            ry_match = re.search(r'ry\s*=\s*["\']?(\d+\.?\d*)["\']?', element_str)
            
            if r_match:
                radius = int(float(r_match.group(1)))
                features['width'] = radius * 2
                features['height'] = radius * 2
            if rx_match:
                features['width'] = int(float(rx_match.group(1))) * 2
            if ry_match:
                features['height'] = int(float(ry_match.group(1))) * 2
            
            # Area calculation
            if features['width'] > 0 and features['height'] > 0:
                features['area'] = features['width'] * features['height']
                features['aspect_ratio'] = features['width'] / features['height']
        
        # Color extraction
        fill_match = re.search(r'fill\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
        stroke_match = re.search(r'stroke\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
        
        if fill_match:
            is_black, color = parse_svg_color(fill_match.group(1))
            features['fill_color'] = color
            if is_black is not None:
                features['is_black_shape'] = is_black
        
        if stroke_match:
            is_black, color = parse_svg_color(stroke_match.group(1))
            features['stroke_color'] = color
            if is_black is not None and features['is_black_shape'] is None:
                features['is_black_shape'] = is_black
        
        # Default to black if no color specified
        if features['is_black_shape'] is None:
            features['is_black_shape'] = True
            
    except Exception as e:
        print(f"  ⚠️  Error parsing shape: {e}")
    
    return features


def extract_shapes_from_svg(svg_path):
    """Extract all shapes from SVG file"""
    shapes = []
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Extract rectangles (both self-closing and paired tags)
        for match in re.finditer(r'<rect\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'rect')
            if features['width'] > 0 or features['height'] > 0:
                shapes.append(features)
        
        # Extract circles (both self-closing and paired tags)
        for match in re.finditer(r'<circle\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'circle')
            if features['width'] > 0 or features['height'] > 0:
                shapes.append(features)
        
        # Extract ellipses (both self-closing and paired tags)
        for match in re.finditer(r'<ellipse\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'ellipse')
            if features['width'] > 0 or features['height'] > 0:
                shapes.append(features)
        
        # Extract paths - most important for this SVG format
        for match in re.finditer(r'<path\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'path')
            shapes.append(features)
        
        # Extract lines
        for match in re.finditer(r'<line\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'line')
            if features['width'] > 0 or features['height'] > 0:
                shapes.append(features)
        
        # Extract polylines (important in these SVGs)
        for match in re.finditer(r'<polyline\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'polyline')
            shapes.append(features)
        
        # Extract polygons
        for match in re.finditer(r'<polygon\s[^>]*(?:/>|>)', content, re.IGNORECASE):
            features = extract_shape_features(match.group(0), 'polygon')
            shapes.append(features)
        
    except Exception as e:
        print(f"  ⚠️  Error reading {svg_path}: {e}")
    
    return shapes


def classify_shape(features):
    """Classify shape as KEEP (0) or REMOVE (1)
    
    KEEP (0): Black shapes - structural/logical elements
    REMOVE (1): Colored shapes - annotations/labels
    """
    
    # If explicitly marked as black, keep it
    if features['is_black_shape']:
        return 0
    
    # If colored, remove it
    if features['fill_color'] or features['stroke_color']:
        if not features['is_black_shape']:
            return 1
    
    # Default to keep (black)
    return 0


def main():
    print("=" * 80)
    print("[*] BUILDING REAL TRAINING DATASET FROM Training_SVG")
    print("=" * 80)
    
    training_svg_dir = Path("Training_SVG")
    output_csv = Path("training_dataset.csv")
    
    if not training_svg_dir.exists():
        print(f"❌ ERROR: {training_svg_dir} folder not found!")
        return
    
    # Find all SVG files
    svg_files = sorted(list(training_svg_dir.glob("*.svg")))
    
    print(f"\n[*] Found {len(svg_files)} SVG files in Training_SVG\n")
    all_shapes = []
    shape_id_counter = 1
    
    # Process each SVG file
    for idx, svg_file in enumerate(svg_files, 1):
        print(f"  [{idx}/{len(svg_files)}] Processing: {svg_file.name}")
        
        shapes = extract_shapes_from_svg(svg_file)
        
        for shape in shapes:
            class_label = classify_shape(shape)
            
            # Ensure is_black_shape is always boolean
            is_black = shape.get('is_black_shape', True)
            if is_black is None:
                is_black = True
            
            shape_record = {
                'shape_id': f'SHAPE_{shape_id_counter:06d}',
                'svg_file': svg_file.name,
                'filename': svg_file.name,
                'shape_type': shape['shape_type'],
                'width': shape['width'],
                'height': shape['height'],
                'area': shape['area'],
                'aspect_ratio': round(shape['aspect_ratio'], 2),
                'fill_color': shape['fill_color'] or 'none',
                'stroke_color': shape['stroke_color'] or 'none',
                'is_black_shape': int(is_black),
                'class': class_label,
            }
            
            all_shapes.append(shape_record)
            shape_id_counter += 1
    
    # Write CSV
    if all_shapes:
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            fieldnames = [
                'shape_id', 'svg_file', 'filename', 'shape_type',
                'width', 'height', 'area', 'aspect_ratio',
                'fill_color', 'stroke_color', 'is_black_shape', 'class'
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_shapes)
        
        print(f"\n✅ Created: {output_csv}")
    else:
        print(f"\n❌ No shapes found!")
        return
    
    # Statistics
    print(f"[*] Total shapes extracted: {len(all_shapes)}")
    
    class_dist = defaultdict(int)
    for shape in all_shapes:
        class_dist[shape['class']] += 1
    
    total = len(all_shapes)
    print(f"\n[*] Class Distribution:")
    print(f"  KEEP (0) - Black shapes:   {class_dist[0]:5d} ({class_dist[0]/total*100:6.1f}%)")
    print(f"  REMOVE (1) - Colored:      {class_dist[1]:5d} ({class_dist[1]/total*100:6.1f}%)")
    
    # Shape types
    shape_types = defaultdict(int)
    for shape in all_shapes:
        shape_types[shape['shape_type']] += 1
    
    print(f"\n[*] Shape Types Found:")
    for stype, count in sorted(shape_types.items(), key=lambda x: x[1], reverse=True):
        print(f"  {stype:12s}: {count:5d}")
    
    print(f"\n✨ Training dataset ready for ML training!")
    print("=" * 80)


if __name__ == "__main__":
    main()
