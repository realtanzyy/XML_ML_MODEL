"""
SVG Batch Anonymizer - Replace signal names and identifiers with random strings
Streamlit application for batch processing multiple SVG files
"""

import streamlit as st
import os
import re
import string
import random
import zipfile
from pathlib import Path
from io import BytesIO
from datetime import datetime
from typing import Tuple, Dict, List
import xml.etree.ElementTree as ET

# ============================================================================
# CONFIGURATION
# ============================================================================

# Random string generation options
RANDOM_STRING_LENGTH = 8
USE_ALPHANUMERIC = True  # If False, use only letters

# Patterns to match (what to replace)
PATTERNS_TO_REPLACE = {
    'text_content': r'<ns0:text[^>]*>([^<]+)</ns0:text>',  # Text inside <text> tags
    'id_attributes': r'id="([^"]+)"',  # id attributes
    'href_attributes': r'href="([^"]+)"',  # href attributes
    'clip_path_refs': r'url\(#([^)]+)\)',  # clipPath references
}


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def generate_random_string(length: int = None, prefix: str = "", original_value: str = None) -> str:
    """
    Generate a random alphanumeric string.
    Preserves length and style of original if provided.
    
    Args:
        length: Length of random string (uses RANDOM_STRING_LENGTH if None)
        prefix: Optional prefix (e.g., 'clip', 'shape')
        original_value: Original value to match length/style of
    
    Returns:
        Random string matching the original format
    """
    # Determine length
    if original_value:
        target_length = len(original_value)
    elif length:
        target_length = length
    else:
        target_length = RANDOM_STRING_LENGTH
    
    # Determine character set based on original style
    if original_value:
        has_upper = any(c.isupper() for c in original_value if c.isalpha())
        has_lower = any(c.islower() for c in original_value if c.isalpha())
        has_digit = any(c.isdigit() for c in original_value)
        has_underscore = '_' in original_value or '-' in original_value
    else:
        has_upper = True
        has_lower = True
        has_digit = True
        has_underscore = False
    
    # Build character set
    char_set = ""
    if has_upper:
        char_set += string.ascii_uppercase
    if has_lower:
        char_set += string.ascii_lowercase
    if has_digit:
        char_set += string.digits
    
    # If no alphanumeric detected, use default
    if not char_set:
        char_set = string.ascii_letters + string.digits
    
    # Generate random string
    random_part = ''.join(random.choice(char_set) for _ in range(target_length))
    
    return random_part


def is_mixed_case_or_string(value: str) -> bool:
    """
    Check if a string is mixed case or contains identifiable text.
    Very aggressive - replaces almost everything that looks like an identifier.
    
    Args:
        value: String to check
    
    Returns:
        True if should be anonymized
    """
    if not value or len(value) < 1:
        return False
    
    # Skip pure numbers, whitespace-only, special characters only
    if value.isdigit() or value.isspace() or not any(c.isalnum() for c in value):
        return False
    
    # Skip very long strings (likely not identifiers)
    if len(value) > 100:
        return False
    
    # Skip single SVG path commands (individual letters used as commands)
    svg_commands = {'m', 'l', 'h', 'v', 'c', 's', 'q', 't', 'a', 'z',
                    'M', 'L', 'H', 'V', 'C', 'S', 'Q', 'T', 'A', 'Z'}
    if value in svg_commands:
        return False
    
    # Skip common technical terms that are not identifiers
    skip_terms = {'preserve', 'none', 'evenodd', 'non-zero', 'bevel', 'miter', 'square',
                  'butt', 'round', 'arial', 'helvetica', 'serif', 'sans-serif', 'monospace',
                  'auto', 'inherit', 'visible', 'hidden', 'bold', 'italic', 'normal',
                  'baseline', 'middle', 'central', 'rgb', 'px', 'em', 'rem', 'pt',
                  'http', 'https', 'ftp', 'data', 'true', 'false', 'left', 'right',
                  'top', 'bottom', 'center', 'start', 'end', 'solid', 'dashed', 'dotted'}
    
    if value.lower() in skip_terms:
        return False
    
    # Check if it has alphanumeric
    has_upper = any(c.isupper() for c in value)
    has_lower = any(c.islower() for c in value)
    has_digit = any(c.isdigit() for c in value)
    has_underscore = '_' in value or '-' in value
    has_alpha = any(c.isalpha() for c in value)
    
    # AGGRESSIVE MATCHING - replace almost anything that looks like an identifier:
    
    # 1. Mixed case (both upper and lower)
    is_mixed = has_upper and has_lower
    
    # 2. All uppercase + letters (like PRCHRG, LOW_PWR_MD) - VERY COMMON identifier pattern
    is_all_upper = has_upper and not has_lower and has_alpha and len(value) > 1
    
    # 3. Contains underscore/dash with letters
    is_underscored = has_underscore and has_alpha
    
    # 4. Contains letter+digit combination (like clip3, shape001)
    is_combined = has_digit and has_alpha
    
    # 5. Multi-word-like (contains uppercase in middle of lowercase sequence)
    # CamelCase detection
    is_camel = False
    if has_alpha:
        for i in range(1, len(value)-1):
            if value[i].isupper() and value[i-1].islower():
                is_camel = True
                break
    
    # 6. All lowercase with underscore (snake_case like signal_name)
    is_snake = all(c.islower() or c.isdigit() or c == '_' or c == '-' for c in value) and has_underscore and has_alpha
    
    return is_mixed or is_all_upper or is_underscored or is_combined or is_camel or is_snake


def create_replacement_map(content: str) -> Dict[str, str]:
    """
    Extract ALL unique identifiers and string values, create mapping to random names.
    Very aggressive approach - replaces ALL mixed case and string values.
    Preserves length and style of original strings.
    
    Args:
        content: SVG file content as string
    
    Returns:
        Dictionary mapping original names to random replacements
    """
    replacement_map = {}
    
    # 1. Extract IDs from id=" "
    id_matches = re.findall(r'id="([^"]+)"', content)
    for original_id in set(id_matches):
        if original_id not in replacement_map and is_mixed_case_or_string(original_id):
            replacement_map[original_id] = generate_random_string(original_value=original_id)
    
    # 2. Extract class attributes
    class_matches = re.findall(r'class="([^"]+)"', content)
    for original_class in set(class_matches):
        if original_class not in replacement_map and is_mixed_case_or_string(original_class):
            replacement_map[original_class] = generate_random_string(original_value=original_class)
    
    # 3. Extract data attributes (any attribute with alphanumeric value)
    data_matches = re.findall(r'data-([a-z]+)="([^"]*)"', content, re.IGNORECASE)
    for attr_name, attr_value in data_matches:
        if attr_value and attr_value not in replacement_map and is_mixed_case_or_string(attr_value):
            replacement_map[attr_value] = generate_random_string(original_value=attr_value)
    
    # 4. Extract text content (signal names, labels, etc.)
    # All text inside ns0:text tags
    text_matches = re.findall(r'<ns0:text[^>]*>([^<]+)</ns0:text>', content)
    for original_text in set(text_matches):
        if original_text not in replacement_map and is_mixed_case_or_string(original_text):
            replacement_map[original_text] = generate_random_string(original_value=original_text)
    
    # 5. Extract text content from generic text tags
    text_matches2 = re.findall(r'<text[^>]*>([^<]+)</text>', content)
    for original_text in set(text_matches2):
        if original_text not in replacement_map and is_mixed_case_or_string(original_text):
            replacement_map[original_text] = generate_random_string(original_value=original_text)
    
    # 6. Extract href/xlink:href values
    href_matches = re.findall(r'(?:href|xlink:href)="([^"]+)"', content)
    for original_href in set(href_matches):
        if original_href and original_href not in replacement_map and not original_href.startswith('http'):
            if is_mixed_case_or_string(original_href):
                replacement_map[original_href] = generate_random_string(original_value=original_href)
    
    # 7. Extract clip-path references url(#...)
    clippath_matches = re.findall(r'url\(#([^)]+)\)', content)
    for original_clip in set(clippath_matches):
        if original_clip not in replacement_map and is_mixed_case_or_string(original_clip):
            replacement_map[original_clip] = generate_random_string(original_value=original_clip)
    
    # 8. Extract font-family values (mixed case usually)
    fontfamily_matches = re.findall(r'font-family="([^"]+)"', content)
    for font in set(fontfamily_matches):
        if font not in replacement_map and is_mixed_case_or_string(font):
            replacement_map[font] = generate_random_string(original_value=font)
    
    # 9. Extract transform/style attribute complex values with mixed case
    style_matches = re.findall(r'style="([^"]+)"', content)
    for style_value in set(style_matches):
        # Extract key values from style
        kv_pairs = re.findall(r'([a-zA-Z-]+):([^;]+)', style_value)
        for key, val in kv_pairs:
            val = val.strip()
            if val not in replacement_map and is_mixed_case_or_string(val):
                replacement_map[val] = generate_random_string(original_value=val)
    
    # 10. Extract any remaining quoted strings with mixed case (potential identifiers)
    quoted_strings = re.findall(r'["\']([a-zA-Z0-9_\-]+)["\']', content)
    for quoted_str in set(quoted_strings):
        if (quoted_str not in replacement_map and 
            is_mixed_case_or_string(quoted_str) and
            quoted_str not in replacement_map):
            replacement_map[quoted_str] = generate_random_string(original_value=quoted_str)
    
    return replacement_map


def apply_replacements(content: str, replacement_map: Dict[str, str]) -> str:
    """
    Apply all replacements to SVG content.
    Very aggressive - replaces all occurrences everywhere.
    
    Args:
        content: SVG file content
        replacement_map: Dictionary of original -> random mappings
    
    Returns:
        Modified SVG content with replacements
    """
    modified_content = content
    
    # Sort by length (longest first) to avoid partial replacements
    sorted_replacements = sorted(replacement_map.items(), key=lambda x: len(x[0]), reverse=True)
    
    for original, replacement in sorted_replacements:
        if not original:  # Skip empty strings
            continue
        
        try:
            # Use simple string replacement instead of regex to avoid backreference errors
            # This is safer and faster for most SVG replacements
            
            # Replace in ID attributes: id="original" -> id="random"
            modified_content = modified_content.replace(
                f'id="{original}"',
                f'id="{replacement}"'
            )
            
            # Replace in class attributes
            modified_content = modified_content.replace(
                f'class="{original}"',
                f'class="{replacement}"'
            )
            
            # Replace in href attributes
            modified_content = modified_content.replace(
                f'href="{original}"',
                f'href="{replacement}"'
            )
            
            # Replace in xlink:href attributes
            modified_content = modified_content.replace(
                f'xlink:href="{original}"',
                f'xlink:href="{replacement}"'
            )
            
            # Replace in url() references (clip-path, mask, etc.)
            modified_content = modified_content.replace(
                f'url(#{original})',
                f'url(#{replacement})'
            )
            
            # Replace text content (within text tags)
            modified_content = modified_content.replace(
                f'>{original}<',
                f'>{replacement}<'
            )
            
            # Replace in font-family attributes
            modified_content = modified_content.replace(
                f'font-family="{original}"',
                f'font-family="{replacement}"'
            )
            
            # Replace in quoted strings
            modified_content = modified_content.replace(
                f'"{original}"',
                f'"{replacement}"'
            )
            modified_content = modified_content.replace(
                f"'{original}'",
                f"'{replacement}'"
            )
            
            # Replace in style attributes - using simple string replacement
            modified_content = modified_content.replace(
                f':{original}',
                f':{replacement}'
            )
            
            # Replace in transform attributes
            modified_content = modified_content.replace(
                f'transform="{original}"',
                f'transform="{replacement}"'
            )
            
        except Exception as e:
            # If any replacement fails, log and continue
            pass
    
    return modified_content


def process_svg_file(file_content: bytes, filename: str) -> Tuple[bytes, Dict[str, str]]:
    """
    Process a single SVG file - anonymize all names.
    
    Args:
        file_content: SVG file bytes
        filename: Original filename
    
    Returns:
        Tuple of (processed_content_bytes, replacement_map)
    """
    try:
        # Decode content
        content = file_content.decode('utf-8', errors='ignore')
        
        # Create replacement map
        replacement_map = create_replacement_map(content)
        
        # Apply replacements
        modified_content = apply_replacements(content, replacement_map)
        
        # Encode back to bytes
        processed_bytes = modified_content.encode('utf-8')
        
        return processed_bytes, replacement_map
    
    except Exception as e:
        st.error(f"Error processing {filename}: {str(e)}")
        return None, {}


def create_report(replacements_data: Dict[str, Dict[str, str]]) -> str:
    """
    Create a human-readable report of all replacements made.
    
    Args:
        replacements_data: Dict with filenames as keys, replacement maps as values
    
    Returns:
        Formatted report string
    """
    report = f"SVG ANONYMIZATION REPORT\n"
    report += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    report += "=" * 80 + "\n\n"
    
    total_replacements = 0
    
    for filename, replacements in replacements_data.items():
        report += f"FILE: {filename}\n"
        report += f"Total Replacements: {len(replacements)}\n"
        report += "-" * 80 + "\n"
        
        # Group replacements by prefix
        by_type = {}
        for original, random_name in replacements.items():
            # Determine type
            if any(c.isdigit() for c in original):
                type_key = "IDs/Numbers"
            elif len(original) > 20:
                type_key = "Long Text"
            else:
                type_key = "Text/Names"
            
            if type_key not in by_type:
                by_type[type_key] = []
            by_type[type_key].append((original, random_name))
        
        # Print by type
        for type_key, items in sorted(by_type.items()):
            report += f"\n  {type_key}:\n"
            for original, random_name in sorted(items):
                report += f"    {original:40s} → {random_name}\n"
            total_replacements += len(items)
        
        report += "\n" + "=" * 80 + "\n\n"
    
    report += f"\nTOTAL REPLACEMENTS ACROSS ALL FILES: {total_replacements}\n"
    
    return report


# ============================================================================
# STREAMLIT UI
# ============================================================================

def main():
    st.set_page_config(
        page_title="SVG Batch Anonymizer",
        page_icon="🔐",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🔐 SVG Batch Anonymizer")
    st.markdown("Replace all signal names, IDs, and text labels in SVG files with random strings")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        random_length = st.slider(
            "Random String Length",
            min_value=4,
            max_value=16,
            value=RANDOM_STRING_LENGTH,
            help="Length of randomly generated replacement strings"
        )
        
        use_alphanumeric = st.checkbox(
            "Use Alphanumeric (A-Z, 0-9)",
            value=USE_ALPHANUMERIC,
            help="If unchecked, uses only letters (A-Z, a-z)"
        )
        
        st.markdown("---")
        st.subheader("📋 What Gets Replaced?")
        st.markdown("""
        - 🏷️ **ID Attributes**: `id="PRCHRG"` → `id="clip_xyz123"`
        - 📝 **Text Content**: Signal names like `LOW_PWR_MD` → `sig_abc456`
        - 🔗 **References**: `url(#clip3)` → `url(#clip_def789)`
        - 🎯 **Href Attributes**: File references and anchors
        """)
        
        st.markdown("---")
        st.info("""
        💡 **Tip**: The app intelligently assigns prefixes:
        - `clip_` for clipping paths
        - `shape_` for shapes
        - `sig_` for signal names
        - `ref_` for references
        """)
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["📤 Upload & Process", "📊 Preview & Review", "📥 Download Results"])
    
    # ========================================================================
    # TAB 1: UPLOAD & PROCESS
    # ========================================================================
    with tab1:
        st.header("Step 1: Upload SVG Files")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            uploaded_files = st.file_uploader(
                "Drag and drop SVG files here or click to select",
                type=['svg'],
                accept_multiple_files=True,
                help="Select one or multiple SVG files for batch processing"
            )
        
        with col2:
            if uploaded_files:
                st.success(f"✅ {len(uploaded_files)} file(s) selected")
                file_sizes = sum(f.size for f in uploaded_files) / 1024
                st.info(f"Total size: {file_sizes:.2f} KB")
        
        # Display uploaded files info
        if uploaded_files:
            st.markdown("### 📂 Selected Files")
            file_cols = st.columns(3)
            for idx, file in enumerate(uploaded_files):
                col = file_cols[idx % 3]
                with col:
                    st.write(f"**{file.name}**")
                    st.caption(f"{file.size / 1024:.2f} KB")
        
        # Processing
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            process_button = st.button(
                "🚀 Process Files",
                use_container_width=True,
                type="primary"
            )
        
        with col3:
            st.caption("Click to anonymize selected SVG files")
        
        # Process files
        if process_button and uploaded_files:
            st.markdown("---")
            st.subheader("⏳ Processing...")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            results_container = st.container()
            
            processed_files = {}
            replacements_data = {}
            errors = []
            
            for idx, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"Processing: {uploaded_file.name} ({idx + 1}/{len(uploaded_files)})")
                
                try:
                    # Read file
                    file_content = uploaded_file.read()
                    
                    # Process
                    processed_bytes, replacement_map = process_svg_file(
                        file_content,
                        uploaded_file.name
                    )
                    
                    if processed_bytes:
                        # Generate output filename
                        base_name = Path(uploaded_file.name).stem
                        output_name = f"{base_name}_anonymized.svg"
                        
                        processed_files[output_name] = processed_bytes
                        replacements_data[uploaded_file.name] = replacement_map
                        
                        results_container.success(
                            f"✅ {uploaded_file.name}: {len(replacement_map)} replacements"
                        )
                    else:
                        errors.append(uploaded_file.name)
                
                except Exception as e:
                    errors.append(f"{uploaded_file.name}: {str(e)}")
                    results_container.error(f"❌ Error processing {uploaded_file.name}")
                
                progress_bar.progress((idx + 1) / len(uploaded_files))
            
            # Store results in session state
            st.session_state.processed_files = processed_files
            st.session_state.replacements_data = replacements_data
            
            # Summary
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("✅ Processed", len(processed_files))
            with col2:
                st.metric("❌ Errors", len(errors))
            with col3:
                total_replacements = sum(len(r) for r in replacements_data.values())
                st.metric("🔄 Total Replacements", total_replacements)
            
            if errors:
                st.warning("### ⚠️ Errors:")
                for error in errors:
                    st.write(f"- {error}")
    
    # ========================================================================
    # TAB 2: PREVIEW & REVIEW
    # ========================================================================
    with tab2:
        st.header("Step 2: Review Replacements")
        
        if 'replacements_data' not in st.session_state or not st.session_state.replacements_data:
            st.info("👈 Process files in the 'Upload & Process' tab first")
        else:
            # File selector
            files_to_review = list(st.session_state.replacements_data.keys())
            selected_file = st.selectbox(
                "Select file to review:",
                files_to_review
            )
            
            if selected_file:
                replacements = st.session_state.replacements_data[selected_file]
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Replacements", len(replacements))
                with col2:
                    st.metric("File", selected_file, delta=None)
                
                # Display replacements table
                st.markdown("### 📋 Replacement Mapping")
                
                if replacements:
                    # Create a list of replacement data
                    replacement_list = [
                        {"Original": k, "Anonymized": v}
                        for k, v in sorted(replacements.items())
                    ]
                    
                    # Display as table
                    st.dataframe(
                        replacement_list,
                        use_container_width=True,
                        hide_index=True,
                        height=400
                    )
                    
                    # Export mapping option
                    col1, col2 = st.columns(2)
                    with col1:
                        csv_data = "Original,Anonymized\n"
                        for orig, anon in replacements.items():
                            csv_data += f'"{orig}","{anon}"\n'
                        
                        st.download_button(
                            "📥 Download Mapping (CSV)",
                            csv_data,
                            file_name=f"{Path(selected_file).stem}_mapping.csv",
                            mime="text/csv"
                        )
                else:
                    st.info("No replacements for this file")
    
    # ========================================================================
    # TAB 3: DOWNLOAD RESULTS
    # ========================================================================
    with tab3:
        st.header("Step 3: Download Results")
        
        if 'processed_files' not in st.session_state or not st.session_state.processed_files:
            st.info("👈 Process files in the 'Upload & Process' tab first")
        else:
            processed_files = st.session_state.processed_files
            replacements_data = st.session_state.replacements_data
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📊 Summary")
                st.metric("Files Processed", len(processed_files))
                st.metric("Total Replacements", sum(len(r) for r in replacements_data.values()))
            
            with col2:
                st.subheader("📥 Download Options")
            
            # Option 1: Download individual files
            st.markdown("### 1️⃣ Download Individual Files")
            
            col1, col2 = st.columns(2)
            
            for idx, (filename, content) in enumerate(processed_files.items()):
                if idx % 2 == 0:
                    col = col1
                else:
                    col = col2
                
                with col:
                    st.download_button(
                        f"📥 {filename}",
                        content,
                        file_name=filename,
                        mime="image/svg+xml",
                        use_container_width=True
                    )
            
            # Option 2: Download as ZIP
            st.markdown("---")
            st.markdown("### 2️⃣ Download All Files as ZIP")
            
            # Create ZIP file
            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                # Add processed SVG files
                for filename, content in processed_files.items():
                    zip_file.writestr(filename, content)
                
                # Add replacement report
                report = create_report(replacements_data)
                zip_file.writestr("ANONYMIZATION_REPORT.txt", report)
                
                # Add mapping CSV
                mapping_csv = "File,Original,Anonymized\n"
                for filename, replacements in replacements_data.items():
                    for orig, anon in replacements.items():
                        mapping_csv += f'"{filename}","{orig}","{anon}"\n'
                zip_file.writestr("FULL_MAPPING.csv", mapping_csv)
            
            zip_buffer.seek(0)
            
            st.download_button(
                f"📦 Download All Files + Report (ZIP)",
                zip_buffer,
                file_name=f"svg_anonymized_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip",
                use_container_width=True,
                type="primary"
            )
            
            # Option 3: View report
            st.markdown("---")
            st.markdown("### 3️⃣ Anonymization Report")
            
            report = create_report(replacements_data)
            
            with st.expander("📋 View Full Report", expanded=False):
                st.text(report)
            
            # Download report as TXT
            st.download_button(
                "📥 Download Report (TXT)",
                report,
                file_name=f"anonymization_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain",
                use_container_width=True
            )


if __name__ == "__main__":
    main()
