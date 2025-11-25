"""
Deep analysis of SVG files for intelligent annotation
Analyzes SVG content to automatically generate annotations
"""

import os
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
import re

def extract_svg_features(svg_path):
    """
    Extract structural and content features from SVG file
    """
    features = {
        'elements_count': 0,
        'has_paths': False,
        'has_circles': False,
        'has_rectangles': False,
        'has_text': False,
        'has_groups': False,
        'has_lines': False,
        'has_polygons': False,
        'text_content': [],
        'complexity_score': 0,
        'element_types': defaultdict(int),
        'approximate_shapes': 0,
        'connections': 0,
    }
    
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
        
        # Define SVG namespace
        ns = {'svg': 'http://www.w3.org/2000/svg'}
        
        # Count all elements
        all_elements = root.findall('.//', ns)
        features['elements_count'] = len(all_elements)
        
        # Check for specific element types
        for elem in all_elements:
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            features['element_types'][tag] += 1
            
            if tag == 'path':
                features['has_paths'] = True
                features['approximate_shapes'] += 1
            elif tag == 'circle':
                features['has_circles'] = True
                features['approximate_shapes'] += 1
            elif tag == 'rect':
                features['has_rectangles'] = True
                features['approximate_shapes'] += 1
            elif tag == 'text':
                features['has_text'] = True
                text = elem.text or ''
                if text.strip():
                    features['text_content'].append(text.strip()[:30])
            elif tag == 'g':
                features['has_groups'] = True
            elif tag == 'line':
                features['has_lines'] = True
                features['connections'] += 1
            elif tag == 'polygon' or tag == 'polyline':
                features['has_polygons'] = True
                features['approximate_shapes'] += 1
        
        # Calculate complexity score
        features['complexity_score'] = min(10, features['elements_count'] // 20)
        
    except Exception as e:
        print(f"⚠️  Error parsing {svg_path}: {e}")
    
    return features

def analyze_filename(filename):
    """
    Extract information from filename patterns
    """
    info = {
        'base_type': '',
        'index': '',
        'has_index': False,
    }
    
    if 'Logic' in filename or 'logic' in filename:
        info['base_type'] = 'Logic Diagram'
        match = re.search(r'\((\d+)\)', filename)
        if match:
            info['index'] = match.group(1)
            info['has_index'] = True
    elif 'description' in filename:
        info['base_type'] = 'Description/Documentation'
        match = re.search(r'description_(\d+)', filename)
        if match:
            info['index'] = match.group(1)
            info['has_index'] = True
    elif 'modified_xml' in filename:
        info['base_type'] = 'Modified XML Diagram'
        match = re.search(r'\((\d+)\)', filename)
        if match:
            info['index'] = match.group(1)
            info['has_index'] = True
    elif 'BLKDIAG' in filename:
        info['base_type'] = 'Block Diagram'
    elif 'blkle' in filename or 'TpCycles' in filename:
        info['base_type'] = 'Technical Timing Diagram'
    
    return info

def generate_label(features, filename_info):
    """
    Generate intelligent label based on SVG characteristics
    """
    labels = []
    
    if features['has_paths'] and features['has_text']:
        labels.append('schematic')
    elif features['has_lines'] and features['connections'] > 5:
        labels.append('diagram')
    elif features['has_rectangles'] and features['has_groups']:
        labels.append('block-diagram')
    
    if features['complexity_score'] > 5:
        labels.append('complex')
    elif features['complexity_score'] < 2:
        labels.append('simple')
    else:
        labels.append('moderate')
    
    if filename_info['base_type']:
        labels.append(filename_info['base_type'].lower().replace(' ', '-'))
    
    return '|'.join(labels)

def generate_annotation(features, filename_info, file_size_kb):
    """
    Generate detailed annotation based on analysis
    """
    parts = []
    
    # File type annotation
    if filename_info['base_type']:
        parts.append(f"Type: {filename_info['base_type']}")
    
    # Complexity level
    complexity = features['complexity_score']
    if complexity <= 2:
        parts.append("Complexity: Low (simple shapes/minimal elements)")
    elif complexity <= 5:
        parts.append("Complexity: Medium (moderate detail)")
    else:
        parts.append("Complexity: High (many interconnected elements)")
    
    # Structure description
    structure = []
    if features['has_paths']:
        structure.append("paths")
    if features['has_lines']:
        structure.append("lines")
    if features['has_rectangles']:
        structure.append("rectangles")
    if features['has_circles']:
        structure.append("circles")
    if features['has_polygons']:
        structure.append("polygons")
    if features['has_groups']:
        structure.append("grouped elements")
    
    if structure:
        parts.append(f"Elements: {', '.join(structure)}")
    
    # Text content
    if features['text_content']:
        parts.append(f"Contains text/labels")
    
    # File size note
    if file_size_kb > 300:
        parts.append("Large file - complex diagram")
    elif file_size_kb > 100:
        parts.append("Medium-sized diagram")
    else:
        parts.append("Compact diagram")
    
    return "; ".join(parts)

def analyze_all_svgs(base_path):
    """
    Analyze all SVG files and generate comprehensive annotations
    """
    annotations = []
    
    categories = {
        'Easy': 'easy',
        'Medium': 'medium',
        'Hard': 'hard'
    }
    
    base_dir = Path(base_path)
    
    for folder_name, difficulty in categories.items():
        folder_path = base_dir / folder_name
        
        if not folder_path.exists():
            continue
        
        svg_files = sorted(folder_path.glob('*.svg'))
        print(f"\n🔍 Analyzing {len(svg_files)} files in {folder_name}/...")
        
        for idx, svg_file in enumerate(svg_files, 1):
            # Get file info
            file_size_kb = round(svg_file.stat().st_size / 1024, 2)
            
            # Analyze content
            features = extract_svg_features(svg_file)
            filename_info = analyze_filename(svg_file.name)
            
            # Generate annotations
            annotation = generate_annotation(features, filename_info, file_size_kb)
            label = generate_label(features, filename_info)
            
            # Additional notes
            notes = f"Elements: {features['elements_count']}; "
            notes += f"Shapes: {features['approximate_shapes']}; "
            notes += f"Connections: {features['connections']}"
            
            record = {
                'file_name': svg_file.name,
                'file_path': str(svg_file.relative_to(base_dir.parent)),
                'difficulty': difficulty,
                'category': folder_name,
                'file_size_kb': file_size_kb,
                'annotation': annotation,
                'label': label,
                'notes': notes
            }
            
            annotations.append(record)
            
            if idx % 10 == 0:
                print(f"  ✓ Analyzed {idx}/{len(svg_files)} files...")
        
        print(f"  ✅ Completed {folder_name}")
    
    return annotations

def save_annotations(annotations, output_path):
    """
    Save annotations to CSV
    """
    fieldnames = [
        'file_name',
        'file_path',
        'difficulty',
        'category',
        'file_size_kb',
        'annotation',
        'label',
        'notes'
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(annotations)
    
    print(f"\n✅ Saved {len(annotations)} annotations to CSV")
    print(f"📊 File: {output_path}")
    
    # Print statistics
    easy_count = sum(1 for a in annotations if a['difficulty'] == 'easy')
    medium_count = sum(1 for a in annotations if a['difficulty'] == 'medium')
    hard_count = sum(1 for a in annotations if a['difficulty'] == 'hard')
    
    print(f"\n📈 Statistics:")
    print(f"  Easy:   {easy_count} files")
    print(f"  Medium: {medium_count} files")
    print(f"  Hard:   {hard_count} files")
    print(f"  Total:  {len(annotations)} files")

if __name__ == '__main__':
    base_path = os.path.join(os.getcwd(), 'Name changed')  # Use current directory
    output_csv = os.path.join(os.getcwd(), 'annotation_template_training.csv')  # Save in current directory
    
    print("=" * 70)
    print("🚀 DEEP SVG ANALYSIS & ANNOTATION GENERATION")
    print("=" * 70)
    print(f"\n📁 Analyzing folder: {base_path}\n")
    
    # Analyze all SVGs
    annotations = analyze_all_svgs(base_path)
    
    # Save results
    if annotations:
        save_annotations(annotations, output_csv)
        print("\n✨ Auto-annotation complete! You can now review and refine the annotations.")
    else:
        print("❌ No SVG files found")
