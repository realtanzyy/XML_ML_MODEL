"""
Deep analysis of SVG files for intelligent annotation - Fixed version
Uses regex-based file reading instead of XML parsing to handle corrupted SVG headers
"""

import os
import csv
from pathlib import Path
from collections import defaultdict
import re

def analyze_svg_content_regex(svg_path):
    """
    Analyze SVG file using regex patterns instead of XML parsing
    This handles corrupted/anonymized headers
    """
    features = {
        'element_count': 0,
        'has_paths': False,
        'has_circles': False,
        'has_rectangles': False,
        'has_text': False,
        'has_groups': False,
        'has_lines': False,
        'has_polygons': False,
        'has_complex_shapes': False,
        'complexity_score': 0,
    }
    
    try:
        with open(svg_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Count elements using regex
        features['has_paths'] = bool(re.search(r'<path[^>]*>', content, re.IGNORECASE))
        features['has_circles'] = bool(re.search(r'<circle[^>]*>', content, re.IGNORECASE))
        features['has_rectangles'] = bool(re.search(r'<rect[^>]*>', content, re.IGNORECASE))
        features['has_text'] = bool(re.search(r'<text[^>]*>', content, re.IGNORECASE))
        features['has_groups'] = bool(re.search(r'<g[^>]*>', content, re.IGNORECASE))
        features['has_lines'] = bool(re.search(r'<line[^>]*>', content, re.IGNORECASE))
        features['has_polygons'] = bool(re.search(r'<polygon[^>]*>|<polyline[^>]*>', content, re.IGNORECASE))
        
        # Count specific elements
        path_count = len(re.findall(r'<path[^>]*>', content, re.IGNORECASE))
        circle_count = len(re.findall(r'<circle[^>]*>', content, re.IGNORECASE))
        rect_count = len(re.findall(r'<rect[^>]*>', content, re.IGNORECASE))
        line_count = len(re.findall(r'<line[^>]*>', content, re.IGNORECASE))
        
        features['element_count'] = path_count + circle_count + rect_count + line_count
        
        # Complexity scoring
        if features['has_paths'] and path_count > 50:
            features['has_complex_shapes'] = True
            features['complexity_score'] = min(10, path_count // 30)
        elif features['has_text'] and features['has_groups']:
            features['complexity_score'] = 5
        elif features['element_count'] > 20:
            features['complexity_score'] = 4
        elif features['element_count'] > 10:
            features['complexity_score'] = 3
        elif features['element_count'] > 5:
            features['complexity_score'] = 2
        else:
            features['complexity_score'] = 1
        
    except Exception as e:
        print(f"⚠️  Error analyzing {os.path.basename(svg_path)}: {e}")
    
    return features

def analyze_filename(filename):
    """Extract information from filename patterns"""
    info = {
        'base_type': '',
        'category': '',
    }
    
    if 'Logic' in filename or 'logic' in filename:
        info['base_type'] = 'Logic Diagram'
        info['category'] = 'diagram'
    elif 'description' in filename.lower():
        info['base_type'] = 'Description/Documentation'
        info['category'] = 'documentation'
    elif 'modified_xml' in filename:
        info['base_type'] = 'Modified XML Diagram'
        info['category'] = 'diagram'
    elif 'BLKDIAG' in filename:
        info['base_type'] = 'Block Diagram'
        info['category'] = 'block-diagram'
    elif 'blkle' in filename or 'TpCycles' in filename:
        info['base_type'] = 'Technical Timing Diagram'
        info['category'] = 'timing-diagram'
    else:
        info['base_type'] = 'SVG Diagram'
        info['category'] = 'other'
    
    return info

def generate_label(features, filename_info):
    """Generate intelligent label based on SVG characteristics"""
    labels = []
    
    # Type-based labels
    if filename_info['base_type']:
        labels.append(filename_info['category'])
    
    # Complexity labels
    if features['complexity_score'] >= 7:
        labels.append('complex')
    elif features['complexity_score'] >= 4:
        labels.append('moderate')
    else:
        labels.append('simple')
    
    # Element-based labels
    if features['has_paths'] and features['has_circles']:
        labels.append('schematic')
    elif features['has_lines'] and features['element_count'] > 10:
        labels.append('circuit')
    elif features['has_text'] and features['has_groups']:
        labels.append('structured')
    
    return '|'.join(set(labels))  # Remove duplicates

def generate_annotation(features, filename_info, file_size_kb):
    """Generate detailed annotation based on analysis"""
    parts = []
    
    # File type
    if filename_info['base_type']:
        parts.append(f"Type: {filename_info['base_type']}")
    
    # Complexity
    if features['complexity_score'] >= 7:
        parts.append("Complexity: High (many elements, intricate design)")
    elif features['complexity_score'] >= 4:
        parts.append("Complexity: Medium (moderate detail and elements)")
    else:
        parts.append("Complexity: Low (simple, few elements)")
    
    # Elements
    elements = []
    if features['has_paths']:
        elements.append("paths")
    if features['has_rectangles']:
        elements.append("rectangles")
    if features['has_circles']:
        elements.append("circles")
    if features['has_lines']:
        elements.append("connectors")
    if features['has_text']:
        elements.append("text")
    
    if elements:
        parts.append(f"Contains: {', '.join(elements)}")
    
    # File size categorization
    if file_size_kb > 300:
        parts.append("Large diagram (>300KB)")
    elif file_size_kb > 100:
        parts.append("Medium diagram (100-300KB)")
    else:
        parts.append("Small diagram (<100KB)")
    
    parts.append(f"Elements count: ~{features['element_count']}")
    
    return "; ".join(parts)

def main():
    base_path = os.path.join(os.getcwd(), 'Name changed')  # Use current directory
    output_csv = os.path.join(os.getcwd(), 'annotation_template_training_auto.csv')  # Save in current directory
    
    print("=" * 70)
    print("🚀 DEEP SVG ANALYSIS - REGEX BASED (Handles Anonymized Files)")
    print("=" * 70)
    
    annotations = []
    categories = {'Easy': 'easy', 'Medium': 'medium', 'Hard': 'hard'}
    base_dir = Path(base_path)
    
    for folder_name, difficulty in categories.items():
        folder_path = base_dir / folder_name
        
        if not folder_path.exists():
            continue
        
        svg_files = sorted(folder_path.glob('*.svg'))
        print(f"\n🔍 Analyzing {len(svg_files)} files in {folder_name}/")
        
        for svg_file in svg_files:
            file_size_kb = round(svg_file.stat().st_size / 1024, 2)
            
            # Analyze file
            features = analyze_svg_content_regex(svg_file)
            filename_info = analyze_filename(svg_file.name)
            
            # Generate annotations
            annotation = generate_annotation(features, filename_info, file_size_kb)
            label = generate_label(features, filename_info)
            notes = f"Complexity: {features['complexity_score']}/10; Elements: {features['element_count']}"
            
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
        
        print(f"✅ Completed {folder_name}")
    
    # Save to CSV
    fieldnames = ['file_name', 'file_path', 'difficulty', 'category', 'file_size_kb', 'annotation', 'label', 'notes']
    
    with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(annotations)
    
    print(f"\n✅ Created: annotation_template_training_auto.csv")
    print(f"📊 Total files: {len(annotations)}")
    
    # Statistics
    easy_count = sum(1 for a in annotations if a['difficulty'] == 'easy')
    medium_count = sum(1 for a in annotations if a['difficulty'] == 'medium')
    hard_count = sum(1 for a in annotations if a['difficulty'] == 'hard')
    
    print(f"\n📈 Breakdown:")
    print(f"  Easy:   {easy_count} files")
    print(f"  Medium: {medium_count} files")
    print(f"  Hard:   {hard_count} files")
    print(f"\n✨ Auto-annotation complete! Review and refine as needed.")

if __name__ == '__main__':
    main()
