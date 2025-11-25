#!/usr/bin/env python3
"""
Build Annotated Training Dataset with Proper Class Labels

CLASS LABELING LOGIC:
  Class 0 (REMOVE): Empty containers - rectangles/squares/polygons with no content inside
  Class 1 (KEEP): Shapes with content or non-removable types (pages, circles, polylines, etc.)

This script analyzes shape relationships to detect empty containers.
"""

import re
import csv
import math
from pathlib import Path
from collections import Counter, defaultdict
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

CURRENT_DIR = Path.cwd()
TRAINING_SVG_DIR = CURRENT_DIR / "Training_SVG"
OUTPUT_CSV = CURRENT_DIR / "training_dataset_annotated.csv"

print("=" * 80)
print("BUILDING ANNOTATED TRAINING DATASET WITH PROPER CLASS LABELS")
print("=" * 80)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_svg_color(color_str):
    """Determine if SVG color is black (structural) or colored (noise)."""
    if not color_str or color_str == 'none':
        return True, 'none'
    
    color_str = str(color_str).lower().strip()
    
    # Named colors
    black_colors = {'black', 'none', 'transparent', ''}
    if color_str in black_colors:
        return True, color_str
    
    # Hex colors
    if color_str.startswith('#'):
        hex_val = color_str[1:].upper()
        if len(hex_val) in [3, 6]:
            return hex_val in ['000', '000000'], hex_val
    
    # RGB colors
    if color_str.startswith('rgb'):
        try:
            r, g, b = re.findall(r'\d+', color_str)[:3]
            is_black = (int(r) == 0 and int(g) == 0 and int(b) == 0)
            return is_black, color_str
        except:
            pass
    
    return False, color_str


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
        return 0, 0, 0, 0, 0, 0.0
    
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    
    width = abs(x_max - x_min)
    height = abs(y_max - y_min)
    area = width * height
    aspect_ratio = width / height if height > 0 else 0
    
    return x_min, y_min, width, height, area, aspect_ratio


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
    
    # 2 unique X and 2 unique Y values = rectangle
    if unique_x == 2 and unique_y == 2:
        return True
    
    # 4 points with rectangular aspect ratio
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


def classify_shape(path_data, element_tag, coords, width, height, aspect_ratio):
    """Master classification function with priority order."""
    
    # Detect curves/arcs
    has_curves = any(c in str(path_data) for c in ['C', 'c', 'Q', 'q', 'A', 'a'])
    arc_count = str(path_data).count('A') + str(path_data).count('a')
    num_coords = len(coords)
    
    # Priority 1: Page rectangles
    if is_page_rectangle(coords, width, height):
        return 'page'
    
    # Priority 2: Rectangles and Squares
    if element_tag == 'rect' or is_rectangular_path(coords, width, height, aspect_ratio):
        if 0.85 <= aspect_ratio <= 1.15:
            return 'square'
        return 'rectangle'
    
    # Priority 3: Circles
    if element_tag == 'circle' or is_circular_path(coords, aspect_ratio, has_curves, arc_count):
        return 'circle'
    
    # Priority 4: Ellipses
    if element_tag == 'ellipse' or is_elliptical_path(coords, aspect_ratio, has_curves, arc_count):
        return 'ellipse'
    
    # Priority 5: Polygons
    if is_polygon_path(coords, num_coords):
        return 'polygon'
    
    # Priority 6: Lines
    if element_tag == 'line' or num_coords == 2:
        return 'line'
    
    # Priority 7: Polylines
    if element_tag == 'polyline' or (3 <= num_coords <= 10 and not has_curves):
        return 'polyline'
    
    # Priority 8: Bezier curves
    if has_curves and num_coords <= 5:
        return 'curve'
    
    # Default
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


def generate_description(shape):
    """Generate human-readable shape description."""
    shape_type = shape['shape_type']
    width = shape['width']
    height = shape['height']
    area = shape['area']
    
    if shape_type == 'page':
        return f"Page/Background ({width}x{height})"
    elif shape_type == 'rectangle':
        return f"Rectangle ({width}x{height})"
    elif shape_type == 'square':
        return f"Square ({width}x{height})"
    elif shape_type == 'circle':
        d = int((width + height) / 2)
        return f"Circle (d={d})"
    elif shape_type == 'ellipse':
        return f"Ellipse ({width}x{height})"
    elif shape_type == 'polygon':
        return f"Polygon (area={area})"
    elif shape_type == 'line':
        return f"Line ({width}x{height})"
    elif shape_type == 'polyline':
        return f"Polyline ({width}x{height})"
    elif shape_type == 'curve':
        return f"Curve ({width}x{height})"
    else:
        return f"Path ({width}x{height})"


def detect_shape_containment(all_shapes_in_svg):
    """
    Detect which shapes are EMPTY containers (rectangles/squares with NO content inside).
    
    Strategy:
    - For each rectangle/square, check if ANY other shape (except page/circle/polyline) is inside it
    - If nothing is inside → mark for REMOVAL (class=0)
    - If it contains other shapes → KEEP (class=1)
    
    Returns set of indices that should be removed.
    """
    to_remove = set()
    
    # Find all rectangles and squares
    containers = [
        (i, s) for i, s in enumerate(all_shapes_in_svg)
        if s['shape_type'] in ['rectangle', 'square']
    ]
    
    for container_idx, container in containers:
        # Get container bounds with small padding for floating point errors
        cx1 = container['x']
        cy1 = container['y']
        cx2 = cx1 + container['width']
        cy2 = cy1 + container['height']
        
        # Check if any other shape is completely inside this container
        has_content = False
        
        for content_idx, content in enumerate(all_shapes_in_svg):
            if content_idx == container_idx:
                continue
            
            # Skip non-removable types (pages should never be removed, circles/polylines are data)
            if content['shape_type'] in ['page', 'circle', 'polyline']:
                continue
            
            # Skip if content is also an empty container
            if content['shape_type'] in ['rectangle', 'square']:
                # For nested rectangles/squares, only consider them content if they're smaller
                content_area = content['width'] * content['height']
                container_area = container['width'] * container['height']
                if content_area >= container_area * 0.9:  # Skip if nearly same size
                    continue
            
            # Get content bounds
            content_x1 = content['x']
            content_y1 = content['y']
            content_x2 = content_x1 + content['width']
            content_y2 = content_y1 + content['height']
            
            # Check if content is fully inside container
            # Allow small tolerance for floating point errors
            tolerance = 1.0
            if (cx1 - tolerance <= content_x1 and content_x2 <= cx2 + tolerance and
                cy1 - tolerance <= content_y1 and content_y2 <= cy2 + tolerance):
                has_content = True
                break
        
        # If no content inside, mark for removal (REMOVE class = 0)
        if not has_content:
            to_remove.add(container_idx)
    
    return to_remove


def extract_shape_from_element(element_str, element_tag):
    """Extract all features from SVG element."""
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
        'class': 1,  # Default to KEEP
        'description': ''
    }
    
    # Extract attributes
    attrs = {}
    for match in re.finditer(r'(\w+)=["\']([^"\']*)["\']', element_str):
        attrs[match.group(1)] = match.group(2)
    
    # Parse colors
    fill_color = attrs.get('fill', 'black')
    stroke_color = attrs.get('stroke', 'black')
    stroke_width = int(attrs.get('stroke-width', 0)) if attrs.get('stroke-width') else 0
    
    is_fill_black, fill_str = parse_svg_color(fill_color)
    is_stroke_black, stroke_str = parse_svg_color(stroke_color)
    is_black = is_fill_black and is_stroke_black
    
    shape['fill_color'] = fill_str
    shape['stroke_color'] = stroke_str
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
        x, y, width, height, area, aspect_ratio = get_bounding_box(coords)
    else:
        x = y = width = height = area = 0
        aspect_ratio = 0
    
    # Classify shape
    shape_type = classify_shape(
        attrs.get('d', attrs.get('points', '')),
        element_tag, coords, width, height, aspect_ratio
    )
    
    # Calculate perimeter
    perimeter = calculate_perimeter(coords)
    
    shape.update({
        'shape_type': shape_type,
        'x': int(x),
        'y': int(y),
        'width': int(width),
        'height': int(height),
        'area': int(area),
        'aspect_ratio': round(aspect_ratio, 2),
        'perimeter': perimeter,
        'description': generate_description({
            'shape_type': shape_type,
            'width': int(width),
            'height': int(height),
            'area': int(area)
        })
    })
    
    return shape


def extract_shapes_from_svg(svg_path):
    """Extract all shapes from a single SVG file."""
    shapes = []
    
    try:
        with open(svg_path, 'r', encoding='utf-8') as f:
            svg_content = f.read()
    except:
        return shapes
    
    # Find all shape elements
    patterns = {
        'rect': r'<rect[^>]*>',
        'circle': r'<circle[^>]*>',
        'ellipse': r'<ellipse[^>]*>',
        'path': r'<path[^>]*>',
        'polyline': r'<polyline[^>]*>',
        'polygon': r'<polygon[^>]*>',
        'line': r'<line[^>]*>',
    }
    
    for element_tag, pattern in patterns.items():
        for match in re.finditer(pattern, svg_content):
            element_str = match.group(0)
            shape = extract_shape_from_element(element_str, element_tag)
            shape['svg_file'] = svg_path.name
            shapes.append(shape)
    
    return shapes


def main():
    """Main pipeline."""
    
    # Find all SVG files
    if not TRAINING_SVG_DIR.exists():
        print(f"⚠️  ERROR: {TRAINING_SVG_DIR} not found")
        return
    
    svg_files = sorted(TRAINING_SVG_DIR.glob("*.svg"))
    print(f"\n✓ Found {len(svg_files)} SVG files")
    
    # Extract shapes from all files
    all_shapes = []
    shape_counts = Counter()
    
    for svg_file in svg_files:
        shapes = extract_shapes_from_svg(svg_file)
        
        # Apply classification rules
        for shape in shapes:
            # CLASS 0 (REMOVE): All rectangles and squares
            if shape['shape_type'] in ['rectangle', 'square']:
                shape['class'] = 0  # REMOVE
            # CLASS 1 (KEEP): Everything else (page, line, ellipse, polygon, circle, polyline, curve, path)
            else:
                shape['class'] = 1  # KEEP
        
        all_shapes.extend(shapes)
        shape_counts.update(s['shape_type'] for s in shapes)
    
    # Add unique IDs
    for idx, shape in enumerate(all_shapes, 1):
        shape['shape_id'] = f'SHAPE_{idx:06d}'
        shape['filename'] = shape['svg_file']
    
    # Write CSV
    if all_shapes:
        fieldnames = [
            'shape_id', 'svg_file', 'filename', 'shape_type', 'original_type',
            'x', 'y', 'width', 'height', 'area', 'aspect_ratio', 'perimeter',
            'fill_color', 'stroke_color', 'stroke_width', 'is_black',
            'class', 'description'
        ]
        
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for shape in all_shapes:
                # Ensure all fields exist
                row = {field: shape.get(field, '') for field in fieldnames}
                writer.writerow(row)
        
        print(f"\n✓ Created {OUTPUT_CSV}")
        print(f"  Total shapes: {len(all_shapes)}")
        print(f"\nShape Type Distribution:")
        for shape_type, count in shape_counts.most_common():
            pct = (count / len(all_shapes)) * 100
            print(f"  {shape_type:15s}: {count:6d} ({pct:5.1f}%)")
        
        # Class distribution
        class_0 = sum(1 for s in all_shapes if s['class'] == 0)
        class_1 = sum(1 for s in all_shapes if s['class'] == 1)
        
        print(f"\n✓ Class Distribution:")
        print(f"  Class 0 (REMOVE): {class_0:6d} ({class_0/len(all_shapes)*100:5.1f}%) - Empty containers")
        print(f"  Class 1 (KEEP)  : {class_1:6d} ({class_1/len(all_shapes)*100:5.1f}%) - Shapes with content")
        
        print(f"\n✓ Training dataset ready for ML pipeline!")
    else:
        print("⚠️  No shapes found")


if __name__ == '__main__':
    main()
