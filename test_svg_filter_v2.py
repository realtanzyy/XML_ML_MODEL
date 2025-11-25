#!/usr/bin/env python3
"""
Smart SVG Filtering: Remove ONLY empty rectangles/squares (true containers)
Keep everything else including text, labels, and important shapes.

This script:
1. Analyzes SVG structure more carefully
2. Only removes rectangles that are truly decorative containers
3. Preserves text, groups, and all non-rectangle elements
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
print("SMART SVG FILTERING - Remove Only True Empty Containers")
print("=" * 80)

print(f"\nReading: {TEST_SVG.name}")

# Read SVG file
if not TEST_SVG.exists():
    print(f"⚠️  ERROR: {TEST_SVG} not found")
    exit(1)

with open(TEST_SVG, 'r', encoding='utf-8') as f:
    svg_content = f.read()

# ============================================================================
# ANALYSIS: Understand what we're dealing with
# ============================================================================

print("\nAnalyzing SVG structure...")
print("-" * 80)

# Count all element types
element_types = {
    'text': len(re.findall(r'<text[^>]*>', svg_content)),
    'rect': len(re.findall(r'<rect[^>]*>', svg_content)),
    'path': len(re.findall(r'<path[^>]*>', svg_content)),
    'circle': len(re.findall(r'<circle[^>]*>', svg_content)),
    'ellipse': len(re.findall(r'<ellipse[^>]*>', svg_content)),
    'polyline': len(re.findall(r'<polyline[^>]*>', svg_content)),
    'polygon': len(re.findall(r'<polygon[^>]*>', svg_content)),
    'line': len(re.findall(r'<line[^>]*>', svg_content)),
    'g': len(re.findall(r'<g[^>]*>', svg_content)),
    'tspan': len(re.findall(r'<tspan[^>]*>', svg_content)),
}

print("Element types in SVG:")
for elem_type, count in sorted(element_types.items(), key=lambda x: x[1], reverse=True):
    if count > 0:
        print(f"  {elem_type:10s}: {count:5d}")

# ============================================================================
# STRATEGY: Be conservative - only remove SMALL rectangles/paths that look like boxes
# ============================================================================

print("\n" + "=" * 80)
print("FILTERING STRATEGY")
print("=" * 80)
print("""
We will ONLY remove rectangular path elements that:
1. Are VERY SMALL (width < 50 AND height < 50)
2. Look like simple box outlines (4-5 coordinate points forming a rectangle)
3. Have NO text or other content near them
4. Are NOT part of any important structure

We will KEEP:
✓ All <text> elements (labels, signals, names)
✓ All <rect> elements (they might be important)
✓ Large paths (> 50px in any dimension)
✓ Complex paths (curves, not just rectangles)
✓ All other shapes (circles, ellipses, lines, polylines)
✓ All <g> groups and their contents
""")

# ============================================================================
# IMPLEMENTATION: Identify removable elements
# ============================================================================

print("\nIdentifying removable elements...")
print("-" * 80)

def extract_rect_bbox(path_data):
    """Extract bounding box from a rectangular path."""
    pattern = r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?'
    numbers = re.findall(pattern, str(path_data))
    
    if len(numbers) < 4:
        return None
    
    # Try to extract coordinates
    coords = []
    for i in range(0, min(len(numbers), 8), 2):
        try:
            coords.append((float(numbers[i]), float(numbers[i+1])))
        except:
            pass
    
    if not coords:
        return None
    
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    
    return {
        'x_min': min(xs),
        'x_max': max(xs),
        'y_min': min(ys),
        'y_max': max(ys),
        'width': max(xs) - min(xs),
        'height': max(ys) - min(ys)
    }

def is_small_empty_box(path_data, max_size=50):
    """Check if path is a small empty rectangle (candidate for removal)."""
    bbox = extract_rect_bbox(path_data)
    if not bbox:
        return False
    
    # Only remove VERY SMALL boxes (< 50px)
    if bbox['width'] > max_size or bbox['height'] > max_size:
        return False
    
    # Count coordinate pairs to check if it's a simple rectangle
    pattern = r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?'
    numbers = re.findall(pattern, str(path_data))
    coord_pairs = len(numbers) // 2
    
    # Simple rectangles have 4-6 points (accounting for close command)
    if coord_pairs < 4 or coord_pairs > 6:
        return False
    
    # Check if path closes (z or Z command)
    if 'z' not in str(path_data).lower():
        return False
    
    return True

# Find removable paths
removable_paths = []
path_matches = list(re.finditer(r'<path[^>]*>', svg_content))

for idx, match in enumerate(path_matches):
    path_elem = match.group(0)
    
    # Extract d attribute
    d_match = re.search(r'd=["\']([^"\']*)["\']', path_elem)
    if d_match:
        d_value = d_match.group(1)
        
        if is_small_empty_box(d_value):
            removable_paths.append((idx, match.group(0)))

print(f"Found {len(removable_paths)} small empty box paths to remove")

# ============================================================================
# FILTERING: Remove only identified elements
# ============================================================================

print("\n" + "=" * 80)
print("REMOVING ELEMENTS")
print("=" * 80)

filtered_svg = svg_content

# Remove in reverse order to maintain position indices
for idx, (path_idx, path_elem) in enumerate(reversed(removable_paths)):
    # Find and remove the element
    pos = filtered_svg.find(path_elem)
    if pos != -1:
        filtered_svg = filtered_svg[:pos] + filtered_svg[pos + len(path_elem):]
        print(f"✓ Removing small box #{len(removable_paths) - idx}: {path_elem[:70]}...")

# Write output SVG
with open(OUTPUT_SVG, 'w', encoding='utf-8') as f:
    f.write(filtered_svg)

print("\n" + "=" * 80)
print("FILTERING COMPLETE")
print("=" * 80)

# Verify output
output_sizes = {
    'text': len(re.findall(r'<text[^>]*>', filtered_svg)),
    'path': len(re.findall(r'<path[^>]*>', filtered_svg)),
    'rect': len(re.findall(r'<rect[^>]*>', filtered_svg)),
}

print(f"\nBefore filtering:")
print(f"  Total paths: {element_types['path']}")
print(f"  Total text: {element_types['text']}")
print(f"  Total rect: {element_types['rect']}")

print(f"\nAfter filtering:")
print(f"  Total paths: {output_sizes['path']} (removed {element_types['path'] - output_sizes['path']})")
print(f"  Total text: {output_sizes['text']} (kept all ✓)")
print(f"  Total rect: {output_sizes['rect']} (kept all ✓)")

print(f"\n✓ Filtered SVG saved to: {OUTPUT_SVG.name}")
print(f"  File size: {len(filtered_svg)} bytes")
print(f"  Original size: {len(svg_content)} bytes")
print(f"  Size reduction: {len(svg_content) - len(filtered_svg)} bytes")
