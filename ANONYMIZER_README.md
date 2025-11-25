# SVG Batch Anonymizer 🔐

A Streamlit application for batch processing multiple SVG files and replacing all signal names, IDs, and identifiable text with random strings.

## Features

- 📤 **Batch Upload**: Process multiple SVG files at once
- 🔄 **Intelligent Replacement**: Automatically detects and replaces:
  - Text content (signal names, labels)
  - ID attributes (`id="PRCHRG"` → `id="clip_xyz123"`)
  - Href references
  - ClipPath URL references
  - All mixCase or string identifiers
  
- 🏷️ **Smart Prefixes**: Automatically assigns meaningful prefixes:
  - `clip_` for clipping paths
  - `shape_` for shape elements
  - `sig_` for signal names
  - `ref_` for external references

- 📊 **Detailed Reports**: 
  - Mapping of original → random names
  - Replacement statistics
  - CSV export of all replacements

- 📦 **Multiple Download Options**:
  - Individual anonymized SVG files
  - ZIP archive with all files + reports
  - CSV mapping file
  - Text report

## Installation

### Prerequisites
- Python 3.8+
- pip (Python package manager)

### Setup

1. **Navigate to the project directory**:
```bash
cd "path/to/XML_ML_MODEL"
```

2. **Install dependencies**:
```bash
pip install -r requirements_anonymizer.txt
```

Or if using virtual environment:
```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install requirements
pip install -r requirements_anonymizer.txt
```

## Usage

### Running the Application

```bash
streamlit run svg_batch_anonymizer.py
```

The application will open in your default web browser at `http://localhost:8501`

### Workflow

#### **Step 1: Upload & Process**
1. Click "Drag and drop SVG files here" or use file picker
2. Select one or multiple SVG files
3. (Optional) Configure settings in the sidebar:
   - Adjust random string length (4-16 characters)
   - Toggle between alphanumeric and letters-only
4. Click "🚀 Process Files"
5. Wait for processing to complete

#### **Step 2: Review & Verify**
1. Go to "📊 Preview & Review" tab
2. Select a file from the dropdown
3. Review all replacements made
4. Optionally download CSV mapping of that file

#### **Step 3: Download Results**
1. Go to "📥 Download Results" tab
2. Choose download option:
   - **Individual files**: Download each anonymized SVG separately
   - **ZIP archive**: Download all files + reports in one zip
   - **Reports**: View and download anonymization report

## What Gets Replaced?

The application intelligently identifies and replaces:

### Text Labels
```xml
<!-- Before -->
<ns0:text>PRCHRG</ns0:text>
<!-- After -->
<ns0:text>sig_Kx9mL2pQ</ns0:text>
```

### ID Attributes
```xml
<!-- Before -->
<ns0:clipPath id="clip3">
<!-- After -->
<ns0:clipPath id="clip_Px7qNm3R">
```

### References
```xml
<!-- Before -->
clip-path="url(#clip3)"
<!-- After -->
clip-path="url(#clip_Px7qNm3R)"
```

### Text Content (Signal Names)
```xml
<!-- Before -->
<ns0:text>LOW_PWR_MD</ns0:text>
<!-- After -->
<ns0:text>sig_Wk4jL9pZ</ns0:text>
```

## Configuration

### Random String Length
- **Default**: 8 characters
- **Range**: 4-16 characters
- Longer strings = more secure, less readable

### Character Set
- **Alphanumeric**: A-Z, a-z, 0-9
- **Letters Only**: A-Z, a-z
- Toggle in sidebar configuration

## Output Files

### Anonymized SVG
```
filename_anonymized.svg
```
Original SVG with all names replaced with random strings. Maintains full SVG structure and functionality.

### Replacement Mapping (CSV)
```
Original,Anonymized
PRCHRG,clip_Kx9mL2pQ
LOW_PWR_MD,sig_Wk4jL9pZ
...
```

### Full Mapping (CSV)
```
File,Original,Anonymized
original_file.svg,PRCHRG,clip_Kx9mL2pQ
original_file.svg,LOW_PWR_MD,sig_Wk4jL9pZ
...
```

### Report (TXT)
Detailed human-readable report with:
- Processing timestamp
- Per-file replacement summary
- All replacements grouped by type
- Total replacement statistics

## Example

### Input SVG
```xml
<ns0:svg>
  <ns0:defs>
    <ns0:clipPath id="clip3">
      <ns0:path d="..."/>
    </ns0:clipPath>
  </ns0:defs>
  <ns0:g>
    <ns0:text>LOW_PWR_MD</ns0:text>
  </ns0:g>
</ns0:svg>
```

### Output SVG
```xml
<ns0:svg>
  <ns0:defs>
    <ns0:clipPath id="clip_Px7qNm3R">
      <ns0:path d="..."/>
    </ns0:clipPath>
  </ns0:defs>
  <ns0:g>
    <ns0:text>sig_Wk4jL9pZ</ns0:text>
  </ns0:g>
</ns0:svg>
```

## Features in Detail

### 🎯 Smart Prefix Assignment
The app analyzes each identifier and assigns appropriate prefixes:
- If it contains "clip" → `clip_` prefix
- If it contains "shape" → `shape_` prefix  
- If it contains "group" → `grp_` prefix
- Text labels get → `sig_` prefix
- References get → `ref_` prefix

### 📊 Replacement Mapping
Every replacement is tracked and can be:
- Reviewed in the app
- Exported as CSV for records
- Included in the ZIP archive
- Used to reverse-engineer if needed

### 🔒 Data Privacy
- All processing happens locally on your machine
- No files uploaded to any server
- Original files are never modified
- You control all outputs

## Troubleshooting

### Issue: "Invalid SVG file"
**Solution**: Ensure the file is a valid SVG file with proper XML structure. Check that it's not corrupted.

### Issue: "Special characters in names"
**Solution**: The app handles most special characters, but avoid files with invalid XML characters.

### Issue: "Replacement didn't work for certain text"
**Solution**: The app looks for complete text nodes. Partial matches within longer text are skipped for safety.

## Performance

- **Processing Speed**: Typically < 100ms per SVG file
- **File Size**: Handles SVG files up to 50MB
- **Batch Size**: Limited by available RAM (typically 100+ files at once)

## Limitations

1. **Namespace Handling**: Currently optimized for `ns0:` and `ns1:` prefixes (standard in exported SVGs)
2. **Text-Only**: Only replaces actual text content, not text in attributes
3. **Structure Preservation**: Changes are text-based, SVG structure always preserved
4. **Random Seed**: Each run generates new random names (not reproducible without mapping)

## Tips & Best Practices

✅ **DO:**
- Keep the replacement mapping CSV for records
- Test on a single file first
- Review the preview tab before downloading
- Use the ZIP download for keeping files organized

❌ **DON'T:**
- Delete the mapping if you need to trace original names later
- Process corrupted SVG files
- Expect identical results across runs
- Use same batch twice expecting same replacements

## Extending the Application

To customize replacement patterns, edit the `PATTERNS_TO_REPLACE` dictionary in the code:

```python
PATTERNS_TO_REPLACE = {
    'your_pattern_name': r'your_regex_pattern',
    ...
}
```

## Support & Issues

If you encounter issues:
1. Check if the SVG file is valid (open in a text editor)
2. Verify Python version is 3.8+
3. Try restarting the Streamlit app
4. Check console for error messages

## License

Free to use for personal and commercial projects.

## Version

**SVG Batch Anonymizer v1.0**
- Initial release with core functionality
- Support for text, ID, and reference replacement
- Batch processing with detailed reports

---

**Need help?** Check the sidebar in the app for tips and configuration guidance!
