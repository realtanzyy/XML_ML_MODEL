#!/usr/bin/env python3
"""
Improved SVG Shape Detection and Feature Extraction
Detects: rect, circle, ellipse, polygon, polyline, path, line, curve
Extracts: dimensions, area, aspect ratio, bounding box, geometric properties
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
    
    # Named colors
    if color_str in ['black', 'none']:
        return True if color_str == 'black' else None, color_str
    
    # Hex colors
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
    
    # RGB colors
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
    
    # Extract numbers from path data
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
        return 0, 0, 0, 0, 0, 0  # x, y, width, height, area, aspect_ratio
    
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


def is_rectangular_shape(coords):
    """Check if coordinates form a rectangle (4 corners)"""
    if len(coords) < 4:
        return False
    
    # Get first 4 points
    pts = coords[:4]
    
    # Check if points form a rectangle by verifying opposite sides are parallel
    # and all angles are close to 90 degrees
    def distance(p1, p2):
        return math.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)
    
    # Calculate all edge distances
    edges = [distance(pts[i], pts[(i+1)%4]) for i in range(4)]
    
    # Rectangle should have 2 pairs of equal opposite sides
    sorted_edges = sorted(edges)
    if abs(sorted_edges[0] - sorted_edges[1]) < 1 and abs(sorted_edges[2] - sorted_edges[3]) < 1:
        return True
    
    return False


def detect_shape_from_path(path_data, element_tag='path'):
    """Detect shape type from path data or element tag"""
    if not path_data:
        return element_tag
    
    # Count path commands
    commands = re.findall(r'[MmLlHhVvCcSsQqTtAaZz]', path_data)
    coords = extract_coords_from_path(path_data)
    
    if not coords:
        return element_tag
    
    num_coords = len(coords)
    x, y, width, height, area, aspect_ratio = get_bounding_box(coords)
    
    # Detect explicit shape types first
    if element_tag.lower() == 'rect':
        return 'rectangle'
    if element_tag.lower() == 'circle':
        return 'circle'
    if element_tag.lower() == 'ellipse':
        return 'ellipse'
    if element_tag.lower() == 'polygon':
        return 'polygon'
    if element_tag.lower() == 'line':
        return 'line'
    
    # For path elements, detect based on geometry
    has_curves = 'C' in path_data or 'c' in path_data or 'Q' in path_data or 'q' in path_data
    has_arcs = 'A' in path_data or 'a' in path_data
    arc_count = path_data.count('A') + path_data.count('a')
    
    # Detect circles and ellipses from arc commands and aspect ratio
    if has_arcs:
        if arc_count >= 4 and width > 0 and height > 0:
            # Multiple arcs = likely circle
            return 'circle'
        elif arc_count >= 2:
            # Check aspect ratio for circle vs ellipse
            if 0.85 <= aspect_ratio <= 1.15:
                return 'circle'
            elif aspect_ratio < 0.85 or aspect_ratio > 1.15:
                return 'ellipse'
    
    # Detect circles/ellipses from bezier curves with specific geometry
    if has_curves and not has_arcs and width > 0 and height > 0:
        # Bezier curves forming circular/elliptical shapes
        if 0.85 <= aspect_ratio <= 1.15:
            return 'circle'
        elif 0.5 <= aspect_ratio <= 2.0:
            return 'ellipse'
    
    # Detect lines: 2 points
    if num_coords == 2:
        return 'line'
    
    # Detect rectangles: 4 points forming rectangle
    if num_coords == 4 and is_rectangular_shape(coords) and 'Z' in path_data:
        return 'rectangle'
    
    # Detect rectangles from path with L commands (4 line segments)
    line_count = path_data.count('L') + path_data.count('l')
    if num_coords == 4 and (line_count >= 3 or 'M' in path_data) and 'Z' in path_data:
        # Likely a rectangle based on 4 coordinates and closed path
        x_coords = [c[0] for c in coords]
        y_coords = [c[1] for c in coords]
        x_range = max(x_coords) - min(x_coords)
        y_range = max(y_coords) - min(y_coords)
        if x_range > 0 and y_range > 0:
            return 'rectangle'
    
    # Detect polygons: 5+ points
    if num_coords >= 5 and 'Z' in path_data:
        # Polygon with 5+ vertices
        line_count = path_data.count('L') + path_data.count('l')
        if line_count >= 3 or has_curves or num_coords >= 5:
            return 'polygon'
    
    # Detect polylines: multiple points without closed path
    if num_coords >= 3 and 'Z' not in path_data:
        line_count = path_data.count('L') + path_data.count('l')
        if line_count >= 2:
            return 'polyline'
    
    # Detect curves: bezier curves (C/Q commands)
    if has_curves and not has_arcs and num_coords < 4:
        return 'curve'
    
    # Default
    if element_tag.lower() == 'polyline':
        return 'polyline'
    
    return 'path'


def calculate_shape_properties(coords):
    """Calculate geometric properties of shape"""
    if not coords or len(coords) < 2:
        return {}
    
    # Distances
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
    """Extract shape features from XML element string"""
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
        # Extract basic attributes
        if element_tag.lower() == 'rect':
            x_match = re.search(r'x\s*=\s*["\']?([^"\'>\s]+)', element_str)
            y_match = re.search(r'y\s*=\s*["\']?([^"\'>\s]+)', element_str)
            w_match = re.search(r'width\s*=\s*["\']?([^"\'>\s]+)', element_str)
            h_match = re.search(r'height\s*=\s*["\']?([^"\'>\s]+)', element_str)
            
            if x_match: shape['x'] = int(float(x_match.group(1)))
            if y_match: shape['y'] = int(float(y_match.group(1)))
            if w_match: shape['width'] = int(float(w_match.group(1)))
            if h_match: shape['height'] = int(float(h_match.group(1)))
            
            shape['shape_type'] = 'rectangle'
            if shape['width'] == shape['height'] and shape['width'] > 0:
                shape['shape_type'] = 'square'
        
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
            # Extract path data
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
                    shape['shape_type'] = detect_shape_from_path(path_data, element_tag)
                    
                    # Post-detection refinement for better shape classification
                    if width > 0 and height > 0:
                        aspect = width / height
                        
                        # Refine squares vs rectangles
                        if shape['shape_type'] == 'rectangle':
                            if abs(width - height) < max(width, height) * 0.1:  # Within 10% difference
                                shape['shape_type'] = 'square'
                        
                        # Detect circles from nearly-square geometry with curves
                        if shape['shape_type'] in ['path', 'curve', 'polygon']:
                            if 0.8 <= aspect <= 1.2 and ('C' in path_data or 'c' in path_data or 'Q' in path_data or 'q' in path_data or 'A' in path_data or 'a' in path_data):
                                shape['shape_type'] = 'circle'
                        
                        # Detect ellipses from elongated geometry with curves
                        if shape['shape_type'] in ['path', 'curve', 'polygon']:
                            if (0.4 <= aspect < 0.8 or 1.2 < aspect <= 2.5) and ('C' in path_data or 'c' in path_data or 'Q' in path_data or 'q' in path_data or 'A' in path_data or 'a' in path_data):
                                shape['shape_type'] = 'ellipse'
                        
                        # Detect polygons from closed paths with 5+ points
                        if shape['shape_type'] == 'path' and len(coords) >= 5 and 'Z' in path_data:
                            shape['shape_type'] = 'polygon'
                        
                        # Detect rectangles from closed paths with 4 points
                        if shape['shape_type'] == 'path' and len(coords) == 4 and 'Z' in path_data:
                            if is_rectangular_shape(coords):
                                shape['shape_type'] = 'rectangle'
                                if abs(width - height) < max(width, height) * 0.1:
                                    shape['shape_type'] = 'square'
                    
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
        
        # Calculate area if not already done
        if shape['area'] == 0 and shape['width'] > 0 and shape['height'] > 0:
            shape['area'] = shape['width'] * shape['height']
        
        # Calculate aspect ratio if not already done
        if shape['aspect_ratio'] == 1.0 and shape['height'] > 0:
            shape['aspect_ratio'] = round(shape['width'] / shape['height'], 2)
        
        # Generate description
        shape['description'] = generate_shape_description(shape)
        
    except Exception as e:
        pass
    
    return shape


def generate_shape_description(shape):
    """Generate human-readable description of shape"""
    parts = []
    
    stype = shape['shape_type']
    if stype == 'rectangle':
        if shape['width'] == shape['height']:
            parts.append(f"Square ({shape['width']}x{shape['height']})")
        else:
            parts.append(f"Rectangle ({shape['width']}x{shape['height']})")
    elif stype == 'circle':
        diameter = shape['width']
        parts.append(f"Circle (d={diameter})")
    elif stype == 'ellipse':
        parts.append(f"Ellipse ({shape['width']}x{shape['height']})")
    elif stype == 'polygon':
        parts.append(f"Polygon (area={shape['area']})")
    elif stype == 'line':
        parts.append(f"Line (length~{shape['width']})")
    elif stype == 'curve':
        parts.append(f"Curve (perimeter={shape['perimeter']})")
    elif stype == 'polyline':
        parts.append(f"Polyline ({shape['width']}x{shape['height']})")
    else:
        parts.append(f"Path ({shape['width']}x{shape['height']})")
    
    if shape['stroke_width'] > 0:
        parts.append(f"stroke_width={shape['stroke_width']}")
    
    if not shape['is_black']:
        parts.append("colored")
    
    return ", ".join(parts)


def extract_shapes_from_svg(svg_path):
    """Extract all shapes from SVG file using regex"""
    shapes = []
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Extract all shape elements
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
                
                # Only add shapes with valid dimensions
                if shape['width'] > 0 or shape['height'] > 0 or tag in ['path', 'polyline']:
                    shapes.append(shape)
    
    except Exception as e:
        print(f"Error reading {svg_path}: {e}")
    
    return shapes


def main():
    print("=" * 80)
    print("[*] IMPROVED SVG SHAPE DETECTION AND FEATURE EXTRACTION")
    print("=" * 80)
    
    training_svg_dir = Path("Training_SVG")
    output_csv = Path("training_dataset.csv")
    
    if not training_svg_dir.exists():
        print(f"ERROR: {training_svg_dir} folder not found!")
        return
    
    # Find all SVG files
    svg_files = sorted(list(training_svg_dir.glob("*.svg")))
    print(f"\n[*] Found {len(svg_files)} SVG files\n")
    
    all_shapes = []
    shape_id_counter = 1
    shape_type_counts = defaultdict(int)
    
    # Process each SVG
    for idx, svg_file in enumerate(svg_files, 1):
        print(f"  [{idx}/{len(svg_files)}] {svg_file.name}")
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
        for shape_type in sorted(shape_type_counts.keys()):
            count = shape_type_counts[shape_type]
            pct = (count / len(all_shapes)) * 100
            print(f"  {shape_type:15} : {count:7,} ({pct:5.1f}%)")
        
        print(f"\n[*] Class Distribution:")
        black_count = sum(1 for s in all_shapes if s['is_black'] == 1)
        colored_count = len(all_shapes) - black_count
        print(f"  KEEP (0) - Black  : {black_count:7,} ({(black_count/len(all_shapes)*100):5.1f}%)")
        print(f"  REMOVE (1) - Color: {colored_count:7,} ({(colored_count/len(all_shapes)*100):5.1f}%)")
        
        print("\n[*] Training dataset ready!")
        print("=" * 80)
    else:
        print("No shapes found!")


if __name__ == '__main__':
    main()
