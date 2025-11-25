# XML_ML_MODEL - Training Data Structure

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

