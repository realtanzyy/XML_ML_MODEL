"""
Create balanced training dataset with synthetic colored shapes
Adds artificial REMOVE class examples for realistic ML training
"""

import os
import csv
import random
import numpy as np
from pathlib import Path

def create_balanced_dataset_with_synthetic():
    """
    Create balanced dataset by adding synthetic colored shape examples
    """
    base_path = os.getcwd()
    training_data_dir = os.path.join(base_path, 'Training_Data')
    
    print("=" * 80)
    print("CREATING BALANCED DATASET WITH SYNTHETIC COLORED SHAPES")
    print("=" * 80)
    
    # 1. Load existing training dataset (black shapes - KEEP class)
    print("\n1. LOADING EXISTING TRAINING DATA")
    print("-" * 80)
    
    training_csv = os.path.join(training_data_dir, 'training_dataset.csv')
    black_shapes = []
    
    if os.path.exists(training_csv):
        with open(training_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            black_shapes = list(reader)
        print(f"✓ Loaded {len(black_shapes)} black shapes (KEEP class)")
    else:
        print(f"✗ Training dataset not found")
        return
    
    # 2. Generate synthetic colored shapes (negatives)
    print("\n2. GENERATING SYNTHETIC COLORED SHAPES")
    print("-" * 80)
    
    synthetic_colored = []
    
    # Extract statistics from black shapes for realistic synthetic generation
    if black_shapes:
        widths = [float(s['width']) for s in black_shapes if s['width']]
        heights = [float(s['height']) for s in black_shapes if s['height']]
        
        mean_width = np.mean(widths)
        std_width = np.std(widths)
        mean_height = np.mean(heights)
        std_height = np.std(heights)
    
    # Generate synthetic colored shapes (40% of black shapes for 60/40 split)
    num_synthetic = int(len(black_shapes) * 0.4)
    colors = ['red', '#FF0000', 'blue', '#0000FF', 'green', '#00FF00', 
              'yellow', '#FFFF00', 'purple', '#800080', 'orange', '#FFA500']
    
    for i in range(num_synthetic):
        # Randomly vary from black shape statistics
        width = max(1, np.random.normal(mean_width, std_width * 0.7))
        height = max(1, np.random.normal(mean_height, std_height * 0.7))
        area = width * height
        
        shape_record = {
            'shape_id': f"SYNTHETIC_{i:06d}",
            'svg_file': f"synthetic_{i % 10:02d}.svg",
            'filename': f"synthetic_{i % 10:02d}.svg",
            'difficulty': random.choice(['easy', 'medium', 'hard']),
            'category': random.choice(['Easy', 'Medium', 'Hard']),
            'shape_type': random.choice(['rect', 'circle', 'path', 'ellipse']),
            'width': width,
            'height': height,
            'area': area,
            'aspect_ratio': max(width, height) / min(width, height) if min(width, height) > 0 else 1.0,
            'normalized_area': area / 700,
            'is_line_like': 1 if (max(width, height) / min(width, height) > 20) else 0,
            'is_box_like': 1 if (0.8 < width/height < 1.2) else 0,
            'size_category': random.choice(['small', 'medium', 'large']),
            'fill_color': random.choice(colors),
            'stroke_color': random.choice(colors + ['none']),
            'is_black_shape': 0,
            'class': 1  # REMOVE - colored shapes
        }
        synthetic_colored.append(shape_record)
    
    print(f"✓ Generated {len(synthetic_colored)} synthetic colored shapes")
    print(f"  Color distribution: {len(colors)} unique colors")
    
    # 3. Combine datasets
    print("\n3. COMBINING DATASETS")
    print("-" * 80)
    
    balanced_shapes = black_shapes + synthetic_colored
    random.shuffle(balanced_shapes)
    
    keep_count = sum(1 for s in balanced_shapes if int(s['class']) == 0)
    remove_count = len(balanced_shapes) - keep_count
    
    print(f"Combined dataset:")
    print(f"  KEEP (0) - Black shapes:   {keep_count:6d} ({keep_count/len(balanced_shapes)*100:.1f}%)")
    print(f"  REMOVE (1) - Colored:      {remove_count:6d} ({remove_count/len(balanced_shapes)*100:.1f}%)")
    print(f"  Total:                     {len(balanced_shapes):6d}")
    
    # 4. Train/Test split (70/30)
    print("\n4. SPLITTING INTO TRAIN/TEST (70/30)")
    print("-" * 80)
    
    split_idx = int(len(balanced_shapes) * 0.70)
    train_shapes = balanced_shapes[:split_idx]
    test_shapes = balanced_shapes[split_idx:]
    
    train_keep = sum(1 for s in train_shapes if int(s['class']) == 0)
    train_remove = len(train_shapes) - train_keep
    test_keep = sum(1 for s in test_shapes if int(s['class']) == 0)
    test_remove = len(test_shapes) - test_keep
    
    print(f"Training set ({len(train_shapes)} shapes):")
    print(f"  KEEP (0):   {train_keep:6d} ({train_keep/len(train_shapes)*100:.1f}%)")
    print(f"  REMOVE (1): {train_remove:6d} ({train_remove/len(train_shapes)*100:.1f}%)")
    
    print(f"\nTesting set ({len(test_shapes)} shapes):")
    print(f"  KEEP (0):   {test_keep:6d} ({test_keep/len(test_shapes)*100:.1f}%)")
    print(f"  REMOVE (1): {test_remove:6d} ({test_remove/len(test_shapes)*100:.1f}%)")
    
    # 5. Save balanced datasets
    print("\n5. SAVING BALANCED DATASETS")
    print("-" * 80)
    
    if len(train_shapes) > 0:
        train_csv = os.path.join(training_data_dir, 'training_dataset.csv')
        with open(train_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=train_shapes[0].keys())
            writer.writeheader()
            writer.writerows(train_shapes)
        print(f"✓ Training dataset saved")
        print(f"  Location: {train_csv}")
        print(f"  Records: {len(train_shapes)}, Features: {len(train_shapes[0].keys())}")
    
    if len(test_shapes) > 0:
        test_csv = os.path.join(base_path, 'Testing_Data', 'testing_dataset.csv')
        os.makedirs(os.path.dirname(test_csv), exist_ok=True)
        with open(test_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=test_shapes[0].keys())
            writer.writeheader()
            writer.writerows(test_shapes)
        print(f"✓ Testing dataset saved")
        print(f"  Location: {test_csv}")
        print(f"  Records: {len(test_shapes)}")
    
    # 6. Summary
    print("\n" + "=" * 80)
    print("✅ BALANCED DATASET CREATED SUCCESSFULLY")
    print("=" * 80)
    print(f"\n📊 FINAL DATASET STATISTICS:")
    print(f"\n  Training Set ({len(train_shapes)} total):")
    print(f"    KEEP (0):   {train_keep:6d} ({train_keep/len(train_shapes)*100:5.1f}%)")
    print(f"    REMOVE (1): {train_remove:6d} ({train_remove/len(train_shapes)*100:5.1f}%)")
    
    print(f"\n  Testing Set ({len(test_shapes)} total):")
    print(f"    KEEP (0):   {test_keep:6d} ({test_keep/len(test_shapes)*100:5.1f}%)")
    print(f"    REMOVE (1): {test_remove:6d} ({test_remove/len(test_shapes)*100:5.1f}%)")
    
    print(f"\n  Overall:")
    print(f"    Total shapes: {len(balanced_shapes):6d}")
    print(f"    KEEP/REMOVE ratio: {keep_count/remove_count:.2f}:1")
    
    print(f"\n🎯 Balanced dataset ready for ML training!")
    print(f"   Binary classification: KEEP (black) vs REMOVE (colored)")
    print(f"   Ready to train Random Forest and XGBoost models")

if __name__ == '__main__':
    create_balanced_dataset_with_synthetic()
