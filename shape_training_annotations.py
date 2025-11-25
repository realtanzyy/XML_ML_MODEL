"""
Shape-Focused SVG Analysis for ML Training
Extracts shape information, patterns, and features from Logic SVG files
Optimized for shape detection and classification training
"""

import os
import csv
import re
from pathlib import Path
from collections import defaultdict

def extract_shapes(svg_path):
    """
    Extract detailed shape information from SVG
    Focuses on shape types, counts, and patterns
    """
    shapes = {
        'circles': 0,
        'rectangles': 0,
        'paths': 0,
        'lines': 0,
        'polygons': 0,
        'text_elements': 0,
        'groups': 0,
        'total_shapes': 0,
        'has_filled_shapes': False,
        'has_stroked_shapes': False,
        'shape_types': [],
        'complexity_level': 'unknown',
        'shape_density': 0,
    }
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Count each shape type
        shapes['circles'] = len(re.findall(r'<circle[^>]*>', content, re.IGNORECASE))
        shapes['rectangles'] = len(re.findall(r'<rect[^>]*>', content, re.IGNORECASE))
        shapes['paths'] = len(re.findall(r'<path[^>]*>', content, re.IGNORECASE))
        shapes['lines'] = len(re.findall(r'<line[^>]*>', content, re.IGNORECASE))
        shapes['polygons'] = len(re.findall(r'<polygon[^>]*>|<polyline[^>]*>', content, re.IGNORECASE))
        shapes['text_elements'] = len(re.findall(r'<text[^>]*>', content, re.IGNORECASE))
        shapes['groups'] = len(re.findall(r'<g[^>]*>', content, re.IGNORECASE))
        
        # Total shapes
        shapes['total_shapes'] = (shapes['circles'] + shapes['rectangles'] + 
                                shapes['paths'] + shapes['lines'] + shapes['polygons'])
        
        # Check for fill and stroke attributes
        shapes['has_filled_shapes'] = bool(re.search(r'fill\s*=\s*["\'](?!none)', content, re.IGNORECASE))
        shapes['has_stroked_shapes'] = bool(re.search(r'stroke\s*=\s*["\'](?!none)', content, re.IGNORECASE))
        
        # Build shape type list
        if shapes['circles'] > 0:
            shapes['shape_types'].append('circles')
        if shapes['rectangles'] > 0:
            shapes['shape_types'].append('rectangles')
        if shapes['paths'] > 0:
            shapes['shape_types'].append('paths')
        if shapes['lines'] > 0:
            shapes['shape_types'].append('lines')
        if shapes['polygons'] > 0:
            shapes['shape_types'].append('polygons')
        
        # Determine complexity
        if shapes['total_shapes'] < 10:
            shapes['complexity_level'] = 'very-simple'
        elif shapes['total_shapes'] < 30:
            shapes['complexity_level'] = 'simple'
        elif shapes['total_shapes'] < 100:
            shapes['complexity_level'] = 'moderate'
        elif shapes['total_shapes'] < 300:
            shapes['complexity_level'] = 'complex'
        else:
            shapes['complexity_level'] = 'very-complex'
        
        # Shape density (shapes per KB)
        file_size_kb = os.path.getsize(svg_path) / 1024
        shapes['shape_density'] = round(shapes['total_shapes'] / max(1, file_size_kb), 2)
        
    except Exception as e:
        print(f"⚠️  Error analyzing {os.path.basename(svg_path)}: {e}")
    
    return shapes

def get_shape_description(shapes):
    """Generate descriptive label for shape composition"""
    desc_parts = []
    
    # Primary shape type
    if shapes['paths'] > shapes['circles'] and shapes['paths'] > shapes['rectangles']:
        desc_parts.append('path-based')
    elif shapes['rectangles'] > shapes['circles']:
        desc_parts.append('rectangular')
    elif shapes['circles'] > 0:
        desc_parts.append('circular')
    
    # Interaction type
    if shapes['lines'] > 5:
        desc_parts.append('interconnected')
    if shapes['groups'] > 5:
        desc_parts.append('grouped')
    
    # Style
    if shapes['has_filled_shapes'] and shapes['has_stroked_shapes']:
        desc_parts.append('styled')
    
    # Annotation
    if shapes['text_elements'] > 0:
        desc_parts.append('annotated')
    
    return desc_parts

def analyze_all_logic_svgs(base_path):
    """
    Analyze all SVG files with focus on shapes
    Prioritize Logic files for training
    """
    annotations = []
    categories = {'Easy': 'easy', 'Medium': 'medium', 'Hard': 'hard'}
    base_dir = Path(base_path)
    
    # First priority: Logic files
    logic_files = []
    other_files = []
    
    for folder_name, difficulty in categories.items():
        folder_path = base_dir / folder_name
        
        if not folder_path.exists():
            continue
        
        svg_files = sorted(folder_path.glob('*.svg'))
        
        for svg_file in svg_files:
            if 'logic' in svg_file.name.lower():
                logic_files.append((svg_file, difficulty, folder_name))
            else:
                other_files.append((svg_file, difficulty, folder_name))
    
    print(f"\n📊 Shape Analysis Summary:")
    print(f"   Logic Files Found: {len(logic_files)}")
    print(f"   Other Files: {len(other_files)}")
    print(f"   Total: {len(logic_files) + len(other_files)}\n")
    
    # Analyze Logic files first (primary training data)
    print(f"🔍 Analyzing {len(logic_files)} Logic files (Primary Training Data)...")
    for svg_file, difficulty, folder_name in logic_files:
        file_size_kb = round(svg_file.stat().st_size / 1024, 2)
        shapes = extract_shapes(svg_file)
        shape_desc = get_shape_description(shapes)
        
        # Build comprehensive label
        label_parts = [shapes['complexity_level']]
        label_parts.extend(shape_desc)
        
        # Annotation focused on shapes
        annotation = (f"Logic Diagram with {shapes['total_shapes']} shapes; "
                     f"Circles: {shapes['circles']}, Rectangles: {shapes['rectangles']}, "
                     f"Paths: {shapes['paths']}, Lines: {shapes['lines']}, Polygons: {shapes['polygons']}; "
                     f"Text Elements: {shapes['text_elements']}; "
                     f"Shape Density: {shapes['shape_density']} shapes/KB")
        
        # Detailed notes
        notes = f"Shape Types: {','.join(shapes['shape_types'])}; "
        notes += f"Groups: {shapes['groups']}; "
        notes += f"Fill/Stroke: {shapes['has_filled_shapes']}/{shapes['has_stroked_shapes']}"
        
        record = {
            'file_name': svg_file.name,
            'file_path': str(svg_file.relative_to(base_dir.parent)),
            'difficulty': difficulty,
            'category': folder_name,
            'file_size_kb': file_size_kb,
            'total_shapes': shapes['total_shapes'],
            'shape_types': ','.join(shapes['shape_types']),
            'circles': shapes['circles'],
            'rectangles': shapes['rectangles'],
            'paths': shapes['paths'],
            'lines': shapes['lines'],
            'polygons': shapes['polygons'],
            'text_elements': shapes['text_elements'],
            'complexity': shapes['complexity_level'],
            'annotation': annotation,
            'label': '|'.join(label_parts),
            'notes': notes
        }
        
        annotations.append(record)
    
    # Analyze other files as supplementary data
    if other_files:
        print(f"🔍 Analyzing {len(other_files)} Supporting files...")
        for svg_file, difficulty, folder_name in other_files:
            file_size_kb = round(svg_file.stat().st_size / 1024, 2)
            shapes = extract_shapes(svg_file)
            shape_desc = get_shape_description(shapes)
            
            label_parts = [shapes['complexity_level']]
            label_parts.extend(shape_desc)
            
            annotation = (f"Shape diagram with {shapes['total_shapes']} shapes; "
                         f"Primary: Circles({shapes['circles']}), Rects({shapes['rectangles']}), "
                         f"Paths({shapes['paths']}), Lines({shapes['lines']}); "
                         f"Density: {shapes['shape_density']} shapes/KB")
            
            notes = f"Types: {','.join(shapes['shape_types'])}; Groups: {shapes['groups']}"
            
            record = {
                'file_name': svg_file.name,
                'file_path': str(svg_file.relative_to(base_dir.parent)),
                'difficulty': difficulty,
                'category': folder_name,
                'file_size_kb': file_size_kb,
                'total_shapes': shapes['total_shapes'],
                'shape_types': ','.join(shapes['shape_types']),
                'circles': shapes['circles'],
                'rectangles': shapes['rectangles'],
                'paths': shapes['paths'],
                'lines': shapes['lines'],
                'polygons': shapes['polygons'],
                'text_elements': shapes['text_elements'],
                'complexity': shapes['complexity_level'],
                'annotation': annotation,
                'label': '|'.join(label_parts),
                'notes': notes
            }
            
            annotations.append(record)
    
    return annotations

def save_shape_annotations(annotations, output_csv):
    """Save shape-focused annotations to CSV"""
    fieldnames = [
        'file_name',
        'file_path',
        'difficulty',
        'category',
        'file_size_kb',
        'total_shapes',
        'shape_types',
        'circles',
        'rectangles',
        'paths',
        'lines',
        'polygons',
        'text_elements',
        'complexity',
        'annotation',
        'label',
        'notes'
    ]
    
    with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(annotations)
    
    print(f"\n✅ Created: {os.path.basename(output_csv)}")
    print(f"📊 Total annotations: {len(annotations)}")
    
    # Statistics
    logic_count = sum(1 for a in annotations if 'logic' in a['file_name'].lower())
    print(f"\n📈 Shape Training Data Statistics:")
    print(f"  Logic Files (Primary): {logic_count}")
    print(f"  Supporting Files: {len(annotations) - logic_count}")
    
    # Complexity breakdown
    easy = sum(1 for a in annotations if a['difficulty'] == 'easy')
    medium = sum(1 for a in annotations if a['difficulty'] == 'medium')
    hard = sum(1 for a in annotations if a['difficulty'] == 'hard')
    print(f"\n📊 Difficulty Distribution:")
    print(f"  Easy:   {easy} files")
    print(f"  Medium: {medium} files")
    print(f"  Hard:   {hard} files")
    
    # Shape complexity breakdown
    very_simple = sum(1 for a in annotations if a['complexity'] == 'very-simple')
    simple = sum(1 for a in annotations if a['complexity'] == 'simple')
    moderate = sum(1 for a in annotations if a['complexity'] == 'moderate')
    complex_val = sum(1 for a in annotations if a['complexity'] == 'complex')
    very_complex = sum(1 for a in annotations if a['complexity'] == 'very-complex')
    
    print(f"\n🎨 Shape Complexity Distribution:")
    print(f"  Very Simple: {very_simple} files")
    print(f"  Simple:      {simple} files")
    print(f"  Moderate:    {moderate} files")
    print(f"  Complex:     {complex_val} files")
    print(f"  Very Complex: {very_complex} files")

def main():
    base_path = os.path.join(os.getcwd(), 'Name changed')  # Use current directory
    output_csv = os.path.join(os.getcwd(), 'shape_training_annotations.csv')  # Save in current directory
    
    print("=" * 80)
    print("🎨 SHAPE-FOCUSED SVG ANALYSIS FOR ML TRAINING")
    print("=" * 80)
    print("Prioritizing Logic files for shape detection training\n")
    
    # Analyze all files
    annotations = analyze_all_logic_svgs(base_path)
    
    # Save results
    if annotations:
        save_shape_annotations(annotations, output_csv)
        print(f"\n✨ Shape training annotations ready for ML training!")
    else:
        print("❌ No SVG files found")

if __name__ == '__main__':
    main()
