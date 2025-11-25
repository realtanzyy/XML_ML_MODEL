#!/usr/bin/env python3
"""
Test SVG Filtering: Remove rectangles/squares, keep everything else

This script:
1. Reads an SVG file
2. Identifies rectangles and squares (class 0 = REMOVE)
3. Identifies all other shapes (class 1 = KEEP)
4. Creates a new SVG with only KEEP shapes
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

# ============================================================================
# CONFIGURATION
# ============================================================================

CURRENT_DIR = Path.cwd()
TEST_SVG = CURRENT_DIR / "Training_SVG" / "BLKDIAG3_Frame_anonymized.svg"
OUTPUT_SVG = CURRENT_DIR / "output_1.svg"

print("=" * 80)
print("SVG FILTERING TEST - Remove Rectangles/Squares, Keep Everything Else")
print("=" * 80)

# ============================================================================
# HELPER FUNCTIONS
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


def should_remove_shape(element_str, element_tag):
    """
    Determine if a shape should be removed based on classification.
    
    CLASS 0 (REMOVE): Rectangles and Squares
    CLASS 1 (KEEP): Everything else
    """
    
    # Extract attributes
    attrs = {}
    for match in re.finditer(r'(\w+)=["\']([^"\']*)["\']', element_str):
        attrs[match.group(1)] = match.group(2)
    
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
    
    elif element_tag == 'ellipse':
        cx = float(attrs.get('cx', 0))
        cy = float(attrs.get('cy', 0))
        rx = float(attrs.get('rx', 0))
        ry = float(attrs.get('ry', 0))
        coords = [(cx, cy)]
        width, height = 2 * rx, 2 * ry
    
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
    
    # Apply filtering rules
    # CLASS 0 (REMOVE): Rectangles and Squares
    if shape_type in ['rectangle', 'square']:
        return True  # REMOVE
    
    # CLASS 1 (KEEP): Everything else
    return False  # KEEP


# ============================================================================
# MAIN PROCESSING
# ============================================================================

print(f"\nReading: {TEST_SVG.name}")

# Read SVG file
if not TEST_SVG.exists():
    print(f"⚠️  ERROR: {TEST_SVG} not found")
    exit(1)

with open(TEST_SVG, 'r', encoding='utf-8') as f:
    svg_content = f.read()

# Count shapes
shape_patterns = {
    'rect': r'<rect[^>]*>',
    'circle': r'<circle[^>]*>',
    'ellipse': r'<ellipse[^>]*>',
    'path': r'<path[^>]*>',
    'polyline': r'<polyline[^>]*>',
    'polygon': r'<polygon[^>]*>',
    'line': r'<line[^>]*>',
}

print("\nOriginal SVG content analysis:")
print("-" * 80)

total_shapes = 0
shapes_to_remove = 0
shapes_to_keep = 0
removal_summary = {}

for element_tag, pattern in shape_patterns.items():
    matches = list(re.finditer(pattern, svg_content))
    if matches:
        for match in matches:
            element_str = match.group(0)
            total_shapes += 1
            
            if should_remove_shape(element_str, element_tag):
                shapes_to_remove += 1
                removal_summary[element_tag] = removal_summary.get(element_tag, 0) + 1
            else:
                shapes_to_keep += 1

print(f"Total shapes found: {total_shapes}")
print(f"\nBreakdown:")
print(f"  To REMOVE (Class 0 - Rectangles/Squares): {shapes_to_remove}")
if removal_summary:
    for tag, count in removal_summary.items():
        print(f"    - {tag}: {count}")
print(f"  To KEEP (Class 1 - Everything else): {shapes_to_keep}")

# Now filter the SVG
print("\n" + "=" * 80)
print("FILTERING SVG...")
print("=" * 80)

filtered_svg = svg_content

for element_tag, pattern in shape_patterns.items():
    matches = list(re.finditer(pattern, svg_content))
    # Process in reverse order to maintain position indices
    for match in reversed(matches):
        element_str = match.group(0)
        
        if should_remove_shape(element_str, element_tag):
            # Remove this element
            filtered_svg = filtered_svg[:match.start()] + filtered_svg[match.end():]
            print(f"✓ Removing {element_tag}: {element_str[:60]}...")

# Write output SVG
with open(OUTPUT_SVG, 'w', encoding='utf-8') as f:
    f.write(filtered_svg)

print("\n" + "=" * 80)
print(f"✓ FILTERED SVG saved to: {OUTPUT_SVG.name}")
print("=" * 80)
print(f"\nSummary:")
print(f"  Original shapes: {total_shapes}")
print(f"  Removed: {shapes_to_remove} (Rectangles/Squares)")
print(f"  Kept: {shapes_to_keep} (All other shapes)")
print(f"\n✓ Output file: {OUTPUT_SVG}")
print(f"  You can now open it to verify what was removed and kept.")
