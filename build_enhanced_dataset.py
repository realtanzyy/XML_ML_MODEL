#!/usr/bin/env python3
"""
Enhanced SVG Shape Detection with Proper Geometry Analysis
Detects: rectangles, squares, circles, ellipses, polygons, curves, polylines, lines, paths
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
    
    if color_str.startswith('rgb'):
        match = re.search(r'rgb\((\d+),\s*(\d+),\s*(\d+)\)', color_str)
        if match:
            r, g, b = int(match.group(1)), int(match.group(2)), int(match.group(3))
            is_black = (r < 50 and g < 50 and b < 50)
            return is_black, color_str
    
    return False, color_str


def extract_coordinates(path_data):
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
    
    width = max(0, int(max_x - min_x))
    height = max(0, int(max_y - min_y))
    area = width * height if width > 0 and height > 0 else 0
    aspect_ratio = width / height if height > 0 else (1.0 if width > 0 else 1.0)
    
    return int(min_x), int(min_y), width, height, area, round(aspect_ratio, 2)


def is_circular_path(coords, aspect_ratio, has_curves, arc_count):
    """Determine if path represents a circle"""
    if not coords or len(coords) < 3:
        return False
    
    # Multiple arcs indicate circle
    if arc_count >= 4:
        return True
    
    # Nearly square geometry with curves
    if 0.8 <= aspect_ratio <= 1.2 and (has_curves or arc_count >= 1):
        return True
    
    return False


def is_elliptical_path(coords, aspect_ratio, has_curves, arc_count):
    """Determine if path represents an ellipse"""
    if not coords or len(coords) < 3:
        return False
    
    # Elongated geometry with curves
    if (0.4 <= aspect_ratio < 0.8 or 1.2 < aspect_ratio <= 3.0) and (has_curves or arc_count >= 1):
        return True
    
    return False


def is_page_rectangle(coords, width, height, all_shapes_bbox=None):
    """Detect if rectangle is a page/background element (covers most of canvas)"""
    if not coords or width == 0 or height == 0:
        return False
    
    # Page rectangles are typically very large
    # A page rect usually has area > 1,000,000 pixels (roughly A4 size)
    area = width * height
    if area < 1000000:
        return False
    
    # Check if it's roughly square-ish or has extreme aspect ratio
    # Pages are usually tall (height > width) or nearly square
    aspect = width / height if height > 0 else 1.0
    
    # Pages typically have aspect ratio between 0.5 and 2.0 (not too extreme)
    # AND very large area
    if 0.5 <= aspect <= 2.0 and area > 1000000:
        return True
    
    return False


def is_rectangular_path(coords, width, height):
    """Determine if path represents a rectangle or square"""
    if not coords or len(coords) < 4:
        return False
    
    # Get unique x and y values (with some tolerance)
    x_vals = [int(c[0]) for c in coords]
    y_vals = [int(c[1]) for c in coords]
    
    unique_x = len(set(x_vals))
    unique_y = len(set(y_vals))
    
    # Rectangle should have exactly 2 unique x values and 2 unique y values (or close to it)
    # This handles both perfect rectangles and slightly imperfect ones from path data
    if (unique_x == 2 and unique_y == 2) or (len(coords) == 4):
        return True
    
    # Also check aspect ratio - rectangles have more extreme aspect ratios
    # A rectangle is more elongated than a general polygon
    if width > 0 and height > 0:
        aspect = width / height
        # Rectangles tend to be more extreme (very wide/narrow) or roughly square
        if aspect < 0.3 or aspect > 3.3 or (0.8 <= aspect <= 1.2):
            if len(coords) <= 6:  # Limited point count for rectangles
                return True
    
    return False


def is_polygon_path(coords, num_coords):
    """Determine if path represents a polygon (5+ vertices)"""
    if not coords or num_coords < 5:
        return False
    
    return True


def classify_shape(path_data, element_tag, coords, width, height, aspect_ratio):
    """Classify shape based on path geometry and attributes"""
    
    if not coords or (width == 0 and height == 0):
        return element_tag if element_tag else 'path'
    
    # Count path commands
    arc_count = path_data.count('A') + path_data.count('a')
    has_curves = 'C' in path_data or 'c' in path_data or 'Q' in path_data or 'q' in path_data
    line_count = path_data.count('L') + path_data.count('l')
    num_coords = len(coords)
    is_closed = 'Z' in path_data or 'z' in path_data
    
    # Check for pages first (very large background rectangles)
    if is_closed and is_rectangular_path(coords, width, height) and is_page_rectangle(coords, width, height):
        return 'page'
    
    # Check for rectangles/squares (priority - check before polygons)
    if is_closed and is_rectangular_path(coords, width, height):
        if abs(width - height) < max(width, height) * 0.15:
            return 'square'
        return 'rectangle'
    
    # Check for circles
    if is_circular_path(coords, aspect_ratio, has_curves, arc_count):
        return 'circle'
    
    # Check for ellipses
    if is_elliptical_path(coords, aspect_ratio, has_curves, arc_count):
        return 'ellipse'
    
    # Check for polygons (5+ points, closed path, not rectangular)
    if is_closed and is_polygon_path(coords, num_coords) and not is_rectangular_path(coords, width, height):
        return 'polygon'
    
    # Check for lines (2 points)
    if num_coords == 2 and not has_curves:
        return 'line'
    
    # Check for polylines (3+ points, not closed, mostly line segments)
    if num_coords >= 3 and not is_closed and (line_count >= 2 or num_coords >= 3):
        return 'polyline'
    
    # Check for curves (few points with bezier curves)
    if has_curves and num_coords <= 5:
        return 'curve'
    
    # Default
    return element_tag if element_tag else 'path'


def calculate_perimeter(coords):
    """Calculate perimeter from coordinates"""
    if not coords or len(coords) < 2:
        return 0
    
    perimeter = 0
    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        dist = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        perimeter += dist
    
    return int(perimeter)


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
        # Handle explicit shape elements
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
            r_match = re.search(r'r\s*=\s*["\']?([^"\'>\s]+)', element_str)
            if r_match:
                radius = int(float(r_match.group(1)))
                shape['width'] = radius * 2
                shape['height'] = radius * 2
            shape['shape_type'] = 'circle'
        
        elif element_tag.lower() == 'ellipse':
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
                coords = extract_coordinates(path_data)
                
                if coords:
                    x, y, width, height, area, aspect_ratio = get_bounding_box(coords)
                    shape['x'] = x
                    shape['y'] = y
                    shape['width'] = width
                    shape['height'] = height
                    shape['area'] = area
                    shape['aspect_ratio'] = aspect_ratio
                    shape['perimeter'] = calculate_perimeter(coords)
                    
                    # Classify the shape
                    shape['shape_type'] = classify_shape(path_data, element_tag, coords, width, height, aspect_ratio)
        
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
        
        # Generate description
        shape['description'] = generate_description(shape)
        
    except Exception as e:
        pass
    
    return shape


def generate_description(shape):
    """Generate human-readable description"""
    parts = []
    stype = shape['shape_type']
    
    if stype == 'page':
        parts.append(f"Page/Background ({shape['width']}x{shape['height']})")
    elif stype == 'rectangle':
        parts.append(f"Rectangle ({shape['width']}x{shape['height']})")
    elif stype == 'square':
        parts.append(f"Square ({shape['width']}x{shape['height']})")
    elif stype == 'circle':
        parts.append(f"Circle (d={shape['width']})")
    elif stype == 'ellipse':
        parts.append(f"Ellipse ({shape['width']}x{shape['height']})")
    elif stype == 'polygon':
        parts.append(f"Polygon (area={shape['area']})")
    elif stype == 'line':
        parts.append(f"Line (length~{shape['width']})")
    elif stype == 'polyline':
        parts.append(f"Polyline ({shape['width']}x{shape['height']})")
    elif stype == 'curve':
        parts.append(f"Curve (perimeter={shape['perimeter']})")
    else:
        parts.append(f"Path ({shape['width']}x{shape['height']})")
    
    if shape['stroke_width'] > 0:
        parts.append(f"sw={shape['stroke_width']}")
    
    return ", ".join(parts)


def extract_shapes_from_svg(svg_path):
    """Extract all shapes from SVG file"""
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
                
                # Add all shapes with valid geometry or path data
                if shape['width'] > 0 or shape['height'] > 0 or tag in ['path', 'polyline']:
                    shapes.append(shape)
    
    except Exception as e:
        print(f"Error reading {svg_path}: {e}")
    
    return shapes


def main():
    print("=" * 80)
    print("[*] ENHANCED SVG SHAPE DETECTION")
    print("=" * 80)
    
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
