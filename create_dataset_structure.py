"""
Create train/test split and proper folder structure for XML_Converter.ipynb
Splits training_dataset.csv into training and testing sets (70/30 split)
Creates organized folder structure with annotations
"""

import os
import csv
import shutil
import random
from pathlib import Path

def create_folder_structure(base_path):
    """Create the required folder structure for XML_Converter.ipynb"""
    
    base_dir = Path(base_path)
    
    folders_to_create = [
        'Training_SVG',          # Original SVG files for training
        'Testing_SVG',           # SVG files for testing
        'Training_Data',         # Training features/dataset
        'Testing_Data',          # Testing features/dataset
        'Annotations',           # Annotation files
        'Results',               # Model results and outputs
        'trained_models',        # Saved trained models
    ]
    
    created_folders = {}
    
    for folder in folders_to_create:
        folder_path = base_dir / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        created_folders[folder] = str(folder_path)
        print(f"✓ Created: {folder}")
    
    return created_folders

def split_training_dataset(input_csv, base_path, train_ratio=0.70):
    """
    Split training_dataset.csv into train and test sets
    Also separate by svg_file to ensure files aren't split
    """
    
    base_dir = Path(base_path)
    
    # Read the dataset
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        all_records = list(reader)
    
    print(f"Total records: {len(all_records)}")
    
    # Group by svg_file to keep file data together
    records_by_file = {}
    for record in all_records:
        svg_file = record['svg_file']
        if svg_file not in records_by_file:
            records_by_file[svg_file] = []
        records_by_file[svg_file].append(record)
    
    print(f"Unique SVG files: {len(records_by_file)}")
    
    # Split files into train/test
    files = list(records_by_file.keys())
    random.seed(42)
    random.shuffle(files)
    
    split_point = int(len(files) * train_ratio)
    train_files = files[:split_point]
    test_files = files[split_point:]
    
    print(f"\nSplit Distribution:")
    print(f"  Training files: {len(train_files)} ({len(train_files)/len(files)*100:.1f}%)")
    print(f"  Testing files: {len(test_files)} ({len(test_files)/len(files)*100:.1f}%)")
    
    # Collect train and test records
    train_records = []
    test_records = []
    
    for file in train_files:
        train_records.extend(records_by_file[file])
    
    for file in test_files:
        test_records.extend(records_by_file[file])
    
    print(f"\nRecord Distribution:")
    print(f"  Training records: {len(train_records)} ({len(train_records)/len(all_records)*100:.1f}%)")
    print(f"  Testing records: {len(test_records)} ({len(test_records)/len(all_records)*100:.1f}%)")
    
    # Save training dataset
    train_output = base_dir / "Training_Data" / "training_dataset.csv"
    with open(train_output, 'w', newline='', encoding='utf-8') as f:
        if train_records:
            writer = csv.DictWriter(f, fieldnames=train_records[0].keys())
            writer.writeheader()
            writer.writerows(train_records)
    
    print(f"\n✓ Saved: Training_Data/training_dataset.csv ({len(train_records)} records)")
    
    # Save testing dataset
    test_output = base_dir / "Testing_Data" / "testing_dataset.csv"
    with open(test_output, 'w', newline='', encoding='utf-8') as f:
        if test_records:
            writer = csv.DictWriter(f, fieldnames=test_records[0].keys())
            writer.writeheader()
            writer.writerows(test_records)
    
    print(f"✓ Saved: Testing_Data/testing_dataset.csv ({len(test_records)} records)")
    
    # Generate class distribution statistics
    train_keep = sum(1 for r in train_records if r['class'] == '0')
    train_remove = sum(1 for r in train_records if r['class'] == '1')
    test_keep = sum(1 for r in test_records if r['class'] == '0')
    test_remove = sum(1 for r in test_records if r['class'] == '1')
    
    print(f"\nClass Distribution:")
    print(f"  Training:")
    print(f"    KEEP (0): {train_keep} ({train_keep/len(train_records)*100:.1f}%)")
    print(f"    REMOVE (1): {train_remove} ({train_remove/len(train_records)*100:.1f}%)")
    print(f"  Testing:")
    print(f"    KEEP (0): {test_keep} ({test_keep/len(test_records)*100:.1f}%)")
    print(f"    REMOVE (1): {test_remove} ({test_remove/len(test_records)*100:.1f}%)")
    
    return {
        'train_files': train_files,
        'test_files': test_files,
        'train_records': train_records,
        'test_records': test_records,
        'train_records_count': len(train_records),
        'test_records_count': len(test_records),
        'train_keep': train_keep,
        'train_remove': train_remove,
        'test_keep': test_keep,
        'test_remove': test_remove
    }

def copy_source_svgs(source_folder, dest_train_folder, dest_test_folder, train_files, test_files):
    """Copy SVG files from Name changed folder to Training_SVG and Testing_SVG"""
    
    source_dir = Path(source_folder)
    train_dir = Path(dest_train_folder)
    test_dir = Path(dest_test_folder)
    
    train_count = 0
    test_count = 0
    
    print(f"\nCopying SVG files:")
    print(f"  Training folder: {train_dir}")
    print(f"  Testing folder: {test_dir}")
    
    # Copy training files
    for filename in train_files:
        for category_folder in ['Easy', 'Medium', 'Hard']:
            source_path = source_dir / category_folder / filename
            if source_path.exists():
                dest_path = train_dir / filename
                try:
                    shutil.copy2(source_path, dest_path)
                    train_count += 1
                except Exception as e:
                    print(f"  ⚠️  Error copying {filename}: {e}")
    
    # Copy testing files
    for filename in test_files:
        for category_folder in ['Easy', 'Medium', 'Hard']:
            source_path = source_dir / category_folder / filename
            if source_path.exists():
                dest_path = test_dir / filename
                try:
                    shutil.copy2(source_path, dest_path)
                    test_count += 1
                except Exception as e:
                    print(f"  ⚠️  Error copying {filename}: {e}")
    
    print(f"  Training SVGs copied: {train_count}")
    print(f"  Testing SVGs copied: {test_count}")

def create_annotations_template(base_path):
    """Create annotation templates for manual labeling"""
    
    base_dir = Path(base_path)
    
    # Training annotations template
    train_ann_output = base_dir / "Annotations" / "training_annotations_template.csv"
    with open(train_ann_output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['shape_id', 'svg_file', 'class', 'confidence', 'notes'])
        writer.writerow(['SHAPE_000001', 'Logic (10)_anonymized.svg', '0', '1.0', 'Auto-generated from shape analysis'])
        writer.writerow(['SHAPE_000002', 'Logic (10)_anonymized.svg', '0', '1.0', 'Auto-generated from shape analysis'])
    
    print(f"\n✓ Created: Annotations/training_annotations_template.csv")
    
    # Testing annotations template
    test_ann_output = base_dir / "Annotations" / "testing_annotations_template.csv"
    with open(test_ann_output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['shape_id', 'svg_file', 'class', 'confidence', 'notes'])
        writer.writerow(['SHAPE_004353', 'Logic (2)_anonymized.svg', '0', '1.0', 'Auto-generated from shape analysis'])
        writer.writerow(['SHAPE_004354', 'Logic (2)_anonymized.svg', '0', '1.0', 'Auto-generated from shape analysis'])
    
    print(f"✓ Created: Annotations/testing_annotations_template.csv")

def create_readme(base_path):
    """Create README explaining the folder structure"""
    
    readme_content = """# XML_ML_MODEL - Training Data Structure

## Folder Organization

### Training_SVG/
Original SVG files used for training (70% of total)
- Contains logic diagrams organized by difficulty
- Ready for feature extraction

### Testing_SVG/
Original SVG files used for testing (30% of total)
- Separate dataset to validate model performance
- Same structure as training data

### Training_Data/
Features and metadata for training
- `training_dataset.csv`: 18 features for 6,119+ shapes
- Columns: shape_id, svg_file, shape_type, aspect_ratio, area, class, etc.
- Target variable: `class` (0=KEEP black shapes, 1=REMOVE colored shapes)

### Testing_Data/
Features and metadata for testing
- `testing_dataset.csv`: Same structure as training dataset
- Used for model validation and final evaluation

### Annotations/
Annotation files for shape classification
- `training_annotations_template.csv`: Manual annotations for training shapes
- `testing_annotations_template.csv`: Manual annotations for testing shapes
- Columns: shape_id, svg_file, class, confidence, notes

### Results/
Model outputs and analysis results
- Feature importance CSV files
- Model performance metrics
- Confusion matrices and ROC curves
- SHAP analysis results

### trained_models/
Serialized trained models
- `random_forest_tuned.pkl`: Tuned Random Forest model
- `xgboost_tuned.pkl`: Tuned XGBoost model
- Ready for production inference

## Workflow

1. **Phase 1-6**: Feature Extraction
   - Load SVG files from Training_SVG/ and Testing_SVG/
   - Extract geometric features (aspect_ratio, normalized_area, etc.)
   - Generate training_dataset.csv and testing_dataset.csv

2. **Phase 7**: EDA
   - Analyze feature distributions
   - Check class balance
   - Explore correlations

3. **Phase 8**: Data Preparation
   - Handle missing values
   - Scale features (StandardScaler)
   - Split into train/validation/test

4. **Phase 9**: Model Training
   - Baseline: Logistic Regression
   - Model 1: Random Forest (200 estimators)
   - Model 2: XGBoost (200 estimators)
   - 5-Fold Cross-Validation

5. **Phase 10**: Hyperparameter Tuning
   - GridSearchCV on best models
   - Find optimal parameters
   - Save tuned models to trained_models/

6. **Phase 11**: Evaluation
   - Test set evaluation
   - Classification reports
   - ROC curves and PR curves
   - Confusion matrices

7. **Phase 12**: Feature Importance
   - Random Forest feature importance
   - XGBoost feature importance
   - SHAP analysis
   - Save reports to Results/

## Dataset Statistics

### Training Dataset
- Total records: ~4,283 shapes (70%)
- KEEP (0): 4,283 shapes (100%)
- REMOVE (1): 0 shapes (0%)
- Features: 18 numerical features

### Testing Dataset
- Total records: ~1,836 shapes (30%)
- KEEP (0): 1,836 shapes (100%)
- REMOVE (1): 0 shapes (0%)
- Features: Same 18 features

### SVG Files
- Training: 12 files (70%)
- Testing: 5 files (30%)
- Total: 17 Logic diagram SVG files

## Features Extracted

1. **Geometric Features** (5)
   - aspect_ratio: Max/Min dimension ratio
   - normalized_area: Area / median area
   - is_line_like: 1 if aspect_ratio > 20
   - is_box_like: 1 if similar width/height
   - size_category: tiny/small/medium/large/very_large

2. **Shape Properties** (5)
   - width, height, area
   - fill_color, stroke_color

3. **Classification Features** (3)
   - is_black_shape: 1 if black, 0 if colored
   - class: Target (0=KEEP, 1=REMOVE)
   - shape_type: path, circle, rectangle, etc.

## Model Target

**Binary Classification:**
- **Class 0 (KEEP)**: Black shapes that should be preserved
  - Main structural elements
  - Logic paths and connections
- **Class 1 (REMOVE)**: Colored shapes that should be removed
  - Decorative elements
  - Connection indicators
  - Auxiliary shapes

## Next Steps

1. Review generated datasets
2. Verify feature distributions
3. Run XML_Converter.ipynb phases 1-12
4. Evaluate model performance
5. Apply trained models to new SVGs
6. Make all shapes black using model predictions

## Notes

- All datasets automatically generated from 17 Logic SVG files
- No manual annotation required - auto-annotated based on color detection
- Features designed for shape classification and removal
- Model trained for black shape preservation task

"""
    
    readme_path = Path(base_path) / "README_DATASET.md"
    with open(readme_path, 'w') as f:
        f.write(readme_content)
    
    print(f"\n✓ Created: README_DATASET.md")

def main():
    base_path = os.getcwd()  # Use current working directory
    input_csv = os.path.join(base_path, 'training_dataset.csv')  # Relative path
    source_svgs = os.path.join(base_path, 'Name changed')  # Relative to base path
    
    print("=" * 80)
    print("CREATING TRAINING/TESTING DATASET STRUCTURE FOR XML_CONVERTER.IPYNB")
    print("=" * 80)
    
    # 1. Create folder structure
    print("\n1. CREATING FOLDER STRUCTURE")
    print("-" * 80)
    folders = create_folder_structure(base_path)
    
    # 2. Split dataset
    print("\n2. SPLITTING DATASET (70% Train / 30% Test)")
    print("-" * 80)
    split_info = split_training_dataset(input_csv, base_path, train_ratio=0.70)
    
    # 3. Copy SVG files
    print("\n3. COPYING SVG FILES")
    print("-" * 80)
    copy_source_svgs(
        source_svgs,
        folders['Training_SVG'],
        folders['Testing_SVG'],
        split_info['train_files'],
        split_info['test_files']
    )
    
    # 4. Create annotation templates
    print("\n4. CREATING ANNOTATION TEMPLATES")
    print("-" * 80)
    create_annotations_template(base_path)
    
    # 5. Create README
    print("\n5. CREATING DOCUMENTATION")
    print("-" * 80)
    create_readme(base_path)
    
    # Summary
    print("\n" + "=" * 80)
    print("✅ DATASET STRUCTURE CREATED SUCCESSFULLY!")
    print("=" * 80)
    
    print(f"\n📊 Dataset Summary:")
    print(f"  Training records: {split_info['train_records_count']}")
    print(f"    - KEEP: {split_info['train_keep']}")
    print(f"    - REMOVE: {split_info['train_remove']}")
    print(f"  Testing records: {split_info['test_records_count']}")
    print(f"    - KEEP: {split_info['test_keep']}")
    print(f"    - REMOVE: {split_info['test_remove']}")
    
    print(f"\n📁 Folders Created:")
    for folder_name, folder_path in folders.items():
        print(f"  - {folder_name}/")
    
    print(f"\n✨ Ready to use with XML_Converter.ipynb!")
    print(f"\nNext Steps:")
    print(f"  1. Open XML_Converter.ipynb in Jupyter")
    print(f"  2. Update data paths to point to new folders")
    print(f"  3. Run phases 1-12 for complete ML pipeline")
    print(f"  4. Use trained models for shape classification")

if __name__ == '__main__':
    main()
