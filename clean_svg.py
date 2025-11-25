"""
SVG Cleaner - removes the corrupted XML declaration and any invalid encoding
This creates a clean version that lxml can parse properly
"""

import os

TEST_SVG = "Training_SVG/BLKDIAG3_Frame_anonymized.svg"
CLEAN_SVG = "Training_SVG/BLKDIAG3_Frame_clean.svg"

print(f"Cleaning corrupted SVG file: {TEST_SVG}")

# Read the raw file
with open(TEST_SVG, 'rb') as f:
    content = f.read()

print(f"Original file size: {len(content)} bytes")
print(f"First 200 bytes: {content[:200]}")

# Try to find where the actual SVG content starts
# Look for the first '<' that's part of a valid element

# Find the <svg tag
svg_start = content.find(b'<svg')
if svg_start == -1:
    # Try finding other valid starts
    svg_start = content.find(b'<g')
    if svg_start == -1:
        svg_start = content.find(b'<?xml')

print(f"\nSVG content starts at byte position: {svg_start}")

if svg_start > 0:
    # Extract from the actual SVG content
    svg_content = content[svg_start:]
    
    # Prepend proper XML declaration
    clean_content = b'<?xml version="1.0" encoding="UTF-8"?>\n' + svg_content
else:
    clean_content = content

# Write cleaned file
with open(CLEAN_SVG, 'wb') as f:
    f.write(clean_content)

print(f"✓ Cleaned file written to: {CLEAN_SVG}")
print(f"  New file size: {len(clean_content)} bytes")
print(f"  First 150 bytes: {clean_content[:150]}")

# Test parsing
try:
    from lxml import etree
    tree = etree.parse(CLEAN_SVG)
    print(f"✓ Cleaned SVG parses successfully!")
    
    root = tree.getroot()
    print(f"  Root element: {root.tag}")
    
    # Count elements
    shapes = root.findall(".//{http://www.w3.org/2000/svg}rect")
    shapes += root.findall(".//rect")
    print(f"  Contains {len(shapes)} rect elements")
    
except Exception as e:
    print(f"✗ Error parsing cleaned SVG: {e}")
