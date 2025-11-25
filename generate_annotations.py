"""
Generate annotation template CSV for training from organized SVG files
Scans Easy, Medium, Hard folders and creates training annotations
"""

import os
import csv
from pathlib import Path
from datetime import datetime

def get_svg_files(base_path):
    """
    Scan Easy, Medium, Hard folders and collect all SVG files with their difficulty levels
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
            print(f"⚠️  Folder not found: {folder_path}")
            continue
        
        # Get all SVG files in the folder
        svg_files = list(folder_path.glob('*.svg'))
        
        print(f"Found {len(svg_files)} SVG files in {folder_name}/")
        
        for svg_file in sorted(svg_files):
            file_size_kb = svg_file.stat().st_size / 1024
            
            annotation = {
                'file_name': svg_file.name,
                'file_path': str(svg_file.relative_to(base_dir.parent)),
                'difficulty': difficulty,
                'category': folder_name,
                'file_size_kb': round(file_size_kb, 2),
                'annotation': '',  # To be filled manually
                'label': '',  # To be filled manually
                'notes': ''  # To be filled manually
            }
            
            annotations.append(annotation)
    
    return annotations

def create_annotation_csv(annotations, output_path):
    """
    Create CSV file with annotation template
    """
    if not annotations:
        print("❌ No SVG files found to annotate")
        return
    
    # Define CSV columns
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
    
    # Write CSV file
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write header
        writer.writeheader()
        
        # Write all annotations
        writer.writerows(annotations)
    
    print(f"✅ Created annotation template: {output_path}")
    print(f"📊 Total files: {len(annotations)}")
    
    # Print summary
    easy_count = sum(1 for a in annotations if a['difficulty'] == 'easy')
    medium_count = sum(1 for a in annotations if a['difficulty'] == 'medium')
    hard_count = sum(1 for a in annotations if a['difficulty'] == 'hard')
    
    print(f"\n📈 Breakdown:")
    print(f"  Easy:   {easy_count} files")
    print(f"  Medium: {medium_count} files")
    print(f"  Hard:   {hard_count} files")

if __name__ == '__main__':
    # Set paths
    base_path = os.path.join(os.getcwd(), 'Name changed')  # Use current directory
    output_csv = os.path.join(os.getcwd(), 'annotation_template_training.csv')  # Save in current directory
    
    print("🔍 Scanning SVG files from organized folders...")
    print(f"📁 Base path: {base_path}\n")
    
    # Get all SVG files
    annotations = get_svg_files(base_path)
    
    # Create CSV
    if annotations:
        create_annotation_csv(annotations, output_csv)
        print(f"\n✨ Ready for manual annotation!")
    else:
        print("❌ No SVG files found")
