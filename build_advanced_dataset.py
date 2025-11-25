#!/usr/bin/env python3
"""
Advanced SVG Shape Detection with Geometric Analysis
Properly detects rectangles, squares, circles, ellipses, and other shapes
from path data by analyzing the geometric properties and path commands
"""

import re
import csv
import math
from pathlib import Path
from collections import defaultdict

def parse_svg_color(color_str):
    """Parse SVG color and determine if it's black"""
    if not color_str:
        return None, 'none'
    
    color_str = color_str.strip().lower()
    
    if color_str in ['black', 'none']:
        return True if color_str == 'black' else None, color_str
    
    if color_str.startswith('#'):
        hex_str = color_str[1:]
        if len(hex_str) == 6:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            is_black = (r < 50 and g < 50 and b < 50)
            return is_black, color_str
        elif len(hex_str) == 3:
            r = int(hex_str[0] * 2, 16)
            g = int(hex_str[1] * 2, 16)
            b = int(hex_str[2] * 2, 16)
            is_black = (r < 50 and g < 50 and b < 50)
            return is_black, color_str
    
    if color_str.startswith('rgb'):
        match = re.search(r'rgb\((\d+),\s*(\d+),\s*(\d+)\)', color_str)
        if match:
            r, g, b = int(match.group(1)), int(match.group(2)), int(match.group(3))
            is_black = (r < 50 and g < 50 and b < 50)
            return is_black, color_str
    
    return False, color_str


def extract_coords_from_path(path_data):
    """Extract all coordinate pairs from path data"""
    if not path_data:
        return []
    
    numbers = re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', path_data)
    coords = []
    
    for i in range(0, len(numbers) - 1, 2):
        try:
            x = float(numbers[i])
            y = float(numbers[i + 1])
            coords.append((x, y))
        except (ValueError, IndexError):
            continue
    
    return coords


def get_bounding_box(coords):
    """Calculate bounding box from coordinates"""
    if not coords:
        return 0, 0, 0, 0, 0, 1.0
    
    x_vals = [c[0] for c in coords]
    y_vals = [c[1] for c in coords]
    
    min_x = min(x_vals)
    max_x = max(x_vals)
    min_y = min(y_vals)
    max_y = max(y_vals)
    
    width = int(max_x - min_x)
    height = int(max_y - min_y)
    area = width * height if width > 0 and height > 0 else 0
    aspect_ratio = width / height if height > 0 else 1.0 if width > 0 else 1.0
    
    return int(min_x), int(min_y), width, height, area, aspect_ratio


def is_rectangle(coords, tolerance=5):
    """Check if coordinates form a rectangle"""
    if len(coords) < 4:
        return False
    
    # Get first 4-5 points (rectangle should have 4 corners + close point)
    points = coords[:5] if len(coords) >= 5 else coords[:4]
    
    if len(points) < 4:
        return False
    
    # Check if corners are roughly aligned to axes
    xs = sorted(set([int(p[0]) for p in points[:4]]))
    ys = sorted(set([int(p[1]) for p in points[:4]]))
    
    # Rectangle should have 2 distinct x and 2 distinct y values
    if len(xs) == 2 and len(ys) == 2:
        return True
    
    return False


def is_square(coords, tolerance=5):
    """Check if coordinates form a square"""
    if not is_rectangle(coords, tolerance):
        return False
    
    # Get bounding box
    x_vals = [c[0] for c in coords[:4]]
    y_vals = [c[1] for c in coords[:4]]
    
    width = max(x_vals) - min(x_vals)
    height = max(y_vals) - min(y_vals)
    
    # Square: width approximately equals height
    return abs(width - height) < tolerance


def is_circle(path_data, coords):
    """Check if path represents a circle"""
    if not coords or len(coords) < 4:
        return False
    
    # Circle detection via arc commands
    arc_count = path_data.count('A') + path_data.count('a')
    if arc_count != 4:
        return False
    
    # Check if it's a closed circle (4 quarter arcs)
    # For a perfect circle, all points should be equidistant from center
    x_vals = [c[0] for c in coords]
    y_vals = [c[1] for c in coords]
    
    center_x = (max(x_vals) + min(x_vals)) / 2
    center_y = (max(y_vals) + min(y_vals)) / 2
    
    distances = [math.sqrt((p[0] - center_x)**2 + (p[1] - center_y)**2) for p in coords]
    
    if not distances:
        return False
    
    # Check if distances are consistent (all points same distance from center)
    avg_distance = sum(distances) / len(distances)
    variance = sum((d - avg_distance)**2 for d in distances) / len(distances)
    std_dev = math.sqrt(variance)
    
    # Circle: low standard deviation in distances from center
    return std_dev < avg_distance * 0.1


def is_ellipse(path_data, coords):
    """Check if path represents an ellipse"""
    if not coords or len(coords) < 4:
        return False
    
    # Ellipse detection via arc commands
    arc_count = path_data.count('A') + path_data.count('a')
    if arc_count < 2:
        return False
    
    # Ellipse has arc commands but not necessarily forming a perfect circle
    if arc_count >= 2:
        # Check if width != height (otherwise it's a circle)
        x_vals = [c[0] for c in coords]
        y_vals = [c[1] for c in coords]
        
        width = max(x_vals) - min(x_vals)
        height = max(y_vals) - min(y_vals)
        
        # Ellipse: has arc commands and width differs from height
        return abs(width - height) > 10


def is_polygon(coords):
    """Check if coordinates form a polygon (3+ sided)"""
    if len(coords) < 3:
        return False
    
    # More than 4 points and not aligned to axes = polygon
    if len(coords) >= 5:
        # Check if it's not a rectangle
        if not is_rectangle(coords):
            return True
    
    return False


def is_line(path_data, coords):
    """Check if path represents a simple line"""
    if len(coords) != 2:
        return False
    
    # Simple line: M x1 y1 L x2 y2
    if path_data.count('M') == 1 and path_data.count('L') == 1:
        return True
    
    return False


def is_curve(path_data, coords):
    """Check if path represents a curve or complex shape"""
    if not coords:
        return False
    
    # Has bezier curve commands
    if 'C' in path_data or 'c' in path_data or 'Q' in path_data or 'q' in path_data:
        return True
    
    # Complex path with many points
    if len(coords) > 20:
        return True
    
    return False


def detect_shape_type(path_data, element_tag='path'):
    """Intelligently detect shape type from path data"""
    if not path_data:
        return element_tag
    
    coords = extract_coords_from_path(path_data)
    if not coords:
        return element_tag
    
    # Check in order of specificity
    if is_line(path_data, coords):
        return 'line'
    
    if is_circle(path_data, coords):
        return 'circle'
    
    if is_ellipse(path_data, coords):
        return 'ellipse'
    
    if is_square(coords):
        return 'square'
    
    if is_rectangle(coords):
        return 'rectangle'
    
    if is_polygon(coords):
        return 'polygon'
    
    if is_curve(path_data, coords):
        return 'curve'
    
    if element_tag.lower() == 'polyline':
        return 'polyline'
    
    return 'path'


def calculate_shape_properties(coords):
    """Calculate geometric properties"""
    if not coords or len(coords) < 2:
        return {}
    
    distances = []
    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        dist = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        distances.append(dist)
    
    properties = {
        'perimeter': sum(distances),
        'num_points': len(coords),
        'min_distance': min(distances) if distances else 0,
        'max_distance': max(distances) if distances else 0,
    }
    
    return properties


def extract_shape_from_element(element_str, element_tag):
    """Extract shape features from XML element"""
    shape = {
        'shape_type': element_tag,
        'original_type': element_tag,
        'x': 0,
        'y': 0,
        'width': 0,
        'height': 0,
        'area': 0,
        'aspect_ratio': 1.0,
        'perimeter': 0,
        'fill_color': 'none',
        'stroke_color': 'none',
        'stroke_width': 0,
        'is_black': True,
        'description': '',
    }
    
    try:
        if element_tag.lower() == 'rect':
            x_match = re.search(r'x\s*=\s*["\']?([^"\'>\s]+)', element_str)
            y_match = re.search(r'y\s*=\s*["\']?([^"\'>\s]+)', element_str)
            w_match = re.search(r'width\s*=\s*["\']?([^"\'>\s]+)', element_str)
            h_match = re.search(r'height\s*=\s*["\']?([^"\'>\s]+)', element_str)
            
            if x_match: shape['x'] = int(float(x_match.group(1)))
            if y_match: shape['y'] = int(float(y_match.group(1)))
            if w_match: shape['width'] = int(float(w_match.group(1)))
            if h_match: shape['height'] = int(float(h_match.group(1)))
            
            if shape['width'] == shape['height'] and shape['width'] > 0:
                shape['shape_type'] = 'square'
            else:
                shape['shape_type'] = 'rectangle'
        
        elif element_tag.lower() == 'circle':
            cx_match = re.search(r'cx\s*=\s*["\']?([^"\'>\s]+)', element_str)
            cy_match = re.search(r'cy\s*=\s*["\']?([^"\'>\s]+)', element_str)
            r_match = re.search(r'r\s*=\s*["\']?([^"\'>\s]+)', element_str)
            
            if r_match:
                radius = int(float(r_match.group(1)))
                shape['width'] = radius * 2
                shape['height'] = radius * 2
                if cx_match: shape['x'] = int(float(cx_match.group(1))) - radius
                if cy_match: shape['y'] = int(float(cy_match.group(1))) - radius
            
            shape['shape_type'] = 'circle'
        
        elif element_tag.lower() == 'ellipse':
            cx_match = re.search(r'cx\s*=\s*["\']?([^"\'>\s]+)', element_str)
            cy_match = re.search(r'cy\s*=\s*["\']?([^"\'>\s]+)', element_str)
            rx_match = re.search(r'rx\s*=\s*["\']?([^"\'>\s]+)', element_str)
            ry_match = re.search(r'ry\s*=\s*["\']?([^"\'>\s]+)', element_str)
            
            if rx_match:
                shape['width'] = int(float(rx_match.group(1))) * 2
            if ry_match:
                shape['height'] = int(float(ry_match.group(1))) * 2
            
            shape['shape_type'] = 'ellipse'
        
        elif element_tag.lower() in ['path', 'polyline', 'polygon']:
            d_match = re.search(r'd\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
            points_match = re.search(r'points\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
            
            path_data = None
            if d_match:
                path_data = d_match.group(1)
            elif points_match:
                path_data = points_match.group(1)
            
            if path_data:
                coords = extract_coords_from_path(path_data)
                
                if coords:
                    x, y, width, height, area, aspect_ratio = get_bounding_box(coords)
                    shape['x'] = x
                    shape['y'] = y
                    shape['width'] = width
                    shape['height'] = height
                    shape['area'] = area
                    shape['aspect_ratio'] = round(aspect_ratio, 2)
                    
                    # Detect detailed shape type
                    shape['shape_type'] = detect_shape_type(path_data, element_tag)
                    
                    # Calculate properties
                    props = calculate_shape_properties(coords)
                    if 'perimeter' in props:
                        shape['perimeter'] = int(props['perimeter'])
        
        # Extract colors
        fill_match = re.search(r'fill\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
        stroke_match = re.search(r'stroke\s*=\s*["\']([^"\']+)["\']', element_str, re.IGNORECASE)
        stroke_width_match = re.search(r'stroke-width\s*=\s*["\']?([^"\'>\s]+)', element_str, re.IGNORECASE)
        
        if fill_match:
            is_black, color = parse_svg_color(fill_match.group(1))
            shape['fill_color'] = color
            if is_black is not None:
                shape['is_black'] = is_black
        
        if stroke_match:
            is_black, color = parse_svg_color(stroke_match.group(1))
            shape['stroke_color'] = color
            if is_black is not None and shape['is_black']:
                shape['is_black'] = is_black
        
        if stroke_width_match:
            try:
                shape['stroke_width'] = int(float(stroke_width_match.group(1)))
            except:
                pass
        
        # Calculate area if needed
        if shape['area'] == 0 and shape['width'] > 0 and shape['height'] > 0:
            shape['area'] = shape['width'] * shape['height']
        
        # Calculate aspect ratio if needed
        if shape['aspect_ratio'] == 1.0 and shape['height'] > 0:
            shape['aspect_ratio'] = round(shape['width'] / shape['height'], 2)
        
        # Generate description
        shape['description'] = generate_shape_description(shape)
        
    except Exception as e:
        pass
    
    return shape


def generate_shape_description(shape):
    """Generate human-readable description"""
    parts = []
    
    stype = shape['shape_type']
    if stype == 'square':
        side = shape['width']
        parts.append(f"Square ({side}x{side})")
    elif stype == 'rectangle':
        parts.append(f"Rectangle ({shape['width']}x{shape['height']})")
    elif stype == 'circle':
        diameter = shape['width']
        parts.append(f"Circle (d={diameter})")
    elif stype == 'ellipse':
        parts.append(f"Ellipse ({shape['width']}x{shape['height']})")
    elif stype == 'polygon':
        parts.append(f"Polygon ({shape['width']}x{shape['height']})")
    elif stype == 'line':
        parts.append(f"Line (length~{shape['width']})")
    elif stype == 'curve':
        parts.append(f"Curve ({shape['width']}x{shape['height']})")
    elif stype == 'polyline':
        parts.append(f"Polyline ({shape['width']}x{shape['height']})")
    else:
        parts.append(f"Path ({shape['width']}x{shape['height']})")
    
    if shape['stroke_width'] > 0:
        parts.append(f"sw={shape['stroke_width']}")
    
    if not shape['is_black']:
        parts.append("colored")
    
    return ", ".join(parts)


def extract_shapes_from_svg(svg_path):
    """Extract all shapes from SVG file"""
    shapes = []
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        element_patterns = [
            (r'<rect\s[^>]*(?:/>|>)', 'rect'),
            (r'<circle\s[^>]*(?:/>|>)', 'circle'),
            (r'<ellipse\s[^>]*(?:/>|>)', 'ellipse'),
            (r'<polygon\s[^>]*(?:/>|>)', 'polygon'),
            (r'<polyline\s[^>]*(?:/>|>)', 'polyline'),
            (r'<line\s[^>]*(?:/>|>)', 'line'),
            (r'<path\s[^>]*(?:/>|>)', 'path'),
        ]
        
        for pattern, tag in element_patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                element_str = match.group(0)
                shape = extract_shape_from_element(element_str, tag)
                
                if shape['width'] > 0 or shape['height'] > 0 or tag in ['path', 'polyline']:
                    shapes.append(shape)
    
    except Exception as e:
        print(f"Error reading {svg_path}: {e}")
    
    return shapes


def main():
    print("=" * 90)
    print("[*] ADVANCED SVG SHAPE DETECTION WITH GEOMETRIC ANALYSIS")
    print("=" * 90)
    
    training_svg_dir = Path("Training_SVG")
    output_csv = Path("training_dataset.csv")
    
    if not training_svg_dir.exists():
        print(f"ERROR: {training_svg_dir} folder not found!")
        return
    
    svg_files = sorted(list(training_svg_dir.glob("*.svg")))
    print(f"\n[*] Found {len(svg_files)} SVG files\n")
    
    all_shapes = []
    shape_id_counter = 1
    shape_type_counts = defaultdict(int)
    
    for idx, svg_file in enumerate(svg_files, 1):
        print(f"  [{idx:2d}/{len(svg_files)}] {svg_file.name}")
        shapes = extract_shapes_from_svg(svg_file)
        
        for shape in shapes:
            shape_type_counts[shape['shape_type']] += 1
            
            record = {
                'shape_id': f'SHAPE_{shape_id_counter:06d}',
                'svg_file': svg_file.name,
                'filename': svg_file.name,
                'shape_type': shape['shape_type'],
                'original_type': shape['original_type'],
                'x': shape['x'],
                'y': shape['y'],
                'width': shape['width'],
                'height': shape['height'],
                'area': shape['area'],
                'aspect_ratio': shape['aspect_ratio'],
                'perimeter': shape['perimeter'],
                'fill_color': shape['fill_color'],
                'stroke_color': shape['stroke_color'],
                'stroke_width': shape['stroke_width'],
                'is_black': int(shape['is_black']),
                'class': 0 if shape['is_black'] else 1,
                'description': shape['description'],
            }
            
            all_shapes.append(record)
            shape_id_counter += 1
    
    # Write CSV
    if all_shapes:
        fieldnames = [
            'shape_id', 'svg_file', 'filename', 'shape_type', 'original_type',
            'x', 'y', 'width', 'height', 'area', 'aspect_ratio', 'perimeter',
            'fill_color', 'stroke_color', 'stroke_width', 'is_black', 'class', 'description'
        ]
        
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_shapes)
        
        print(f"\n[*] Created: {output_csv}")
        print(f"[*] Total shapes extracted: {len(all_shapes):,}\n")
        
        print("[*] Shape Type Distribution:")
        sorted_types = sorted(shape_type_counts.items(), key=lambda x: x[1], reverse=True)
        for shape_type, count in sorted_types:
            pct = (count / len(all_shapes)) * 100
            bar_len = int(pct / 2)
            bar = '[' + '=' * bar_len + ' ' * (50 - bar_len) + ']'
            print(f"  {shape_type:15} : {count:7,} ({pct:5.1f}%) {bar}")
        
        print(f"\n[*] Class Distribution:")
        black_count = sum(1 for s in all_shapes if s['is_black'] == 1)
        colored_count = len(all_shapes) - black_count
        print(f"  KEEP (0) - Black  : {black_count:7,} ({(black_count/len(all_shapes)*100):5.1f}%)")
        print(f"  REMOVE (1) - Color: {colored_count:7,} ({(colored_count/len(all_shapes)*100):5.1f}%)")
        
        print("\n[*] Dataset ready for ML training!")
        print("=" * 90)
    else:
        print("No shapes found!")


if __name__ == '__main__':
    main()
