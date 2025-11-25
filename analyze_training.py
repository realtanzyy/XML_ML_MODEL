import pandas as pd

df = pd.read_csv('training_dataset_annotated.csv')

print('Class distribution:')
print(df['class'].value_counts())
print()

print('Class 0 (REMOVE) statistics:')
class0 = df[df['class'] == 0]
print(f'  Count: {len(class0)}')
print(f'  Shape types: {set(class0["shape_type"].unique())}')
print(f'  Original types: {set(class0["original_type"].unique())}')
print(f'  Fill colors: {set(class0["fill_color"].unique())}')
print(f'  Stroke colors: {set(class0["stroke_color"].unique())}')
print(f'  Width range: {class0["width"].min():.0f} - {class0["width"].max():.0f}')
print(f'  Height range: {class0["height"].min():.0f} - {class0["height"].max():.0f}')

print()
print('Class 1 (KEEP) statistics:')
class1 = df[df['class'] == 1]
print(f'  Count: {len(class1)}')
print(f'  Shape types: {set(class1["shape_type"].unique())}')
print(f'  Original types: {set(class1["original_type"].unique())}')
print(f'  Fill colors: {set(class1["fill_color"].unique())}')
print(f'  Stroke colors: {set(class1["stroke_color"].unique())}')
print(f'  Width range: {class1["width"].min():.0f} - {class1["width"].max():.0f}')
print(f'  Height range: {class1["height"].min():.0f} - {class1["height"].max():.0f}')

print('\nSample class 0 rows:')
print(class0[['shape_type', 'width', 'height', 'fill_color', 'stroke_color']].head(10))

print('\nSample class 1 rows:')
print(class1[['shape_type', 'width', 'height', 'fill_color', 'stroke_color']].head(10))
