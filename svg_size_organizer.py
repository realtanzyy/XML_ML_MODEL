"""
SVG Size Organizer - Organize SVGs by file size and compress to ZIP
Streamlit application for organizing multiple SVG files into difficulty categories
"""

import streamlit as st
import os
import shutil
import zipfile
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import subprocess

# ============================================================================
# CONFIGURATION
# ============================================================================

SIZE_CATEGORIES = {
    'easy': {'max_size': 100 * 1024, 'description': '< 100 KB'},           # < 100 KB
    'medium': {'max_size': 300 * 1024, 'description': '100 KB - 300 KB'},   # 100 KB - 300 KB
    'hard': {'max_size': float('inf'), 'description': '≥ 300 KB'}           # >= 300 KB
}


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def format_size(bytes_size: int) -> str:
    """
    Format bytes to human readable size.
    
    Args:
        bytes_size: Size in bytes
    
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024
    return f"{bytes_size:.2f} TB"


def find_svg_files(folder_path: str) -> Dict[str, List[Tuple[str, int]]]:
    """
    Find all 'logic.svg' files recursively in all subfolders.
    
    Args:
        folder_path: Root folder path to search
    
    Returns:
        Dictionary with 'easy', 'medium', 'hard' keys containing lists of (path, size)
    """
    result = {
        'easy': [],
        'medium': [],
        'hard': []
    }
    
    try:
        # Recursively search for logic.svg files
        found_count = 0
        for root, dirs, files in os.walk(folder_path):
            # Case-insensitive search for logic.svg
            for file in files:
                if file.lower() == 'logic.svg':
                    logic_svg_path = os.path.join(root, file)
                    found_count += 1
                    
                    try:
                        file_size = os.path.getsize(logic_svg_path)
                        
                        # Categorize by size
                        if file_size < SIZE_CATEGORIES['easy']['max_size']:
                            result['easy'].append((logic_svg_path, file_size))
                        elif file_size < SIZE_CATEGORIES['medium']['max_size']:
                            result['medium'].append((logic_svg_path, file_size))
                        else:
                            result['hard'].append((logic_svg_path, file_size))
                    
                    except Exception as e:
                        st.warning(f"Could not read size of {logic_svg_path}: {str(e)}")
    
    except Exception as e:
        st.error(f"Error scanning folder: {str(e)}")
    
    return result


def organize_into_temp_folders(svg_files: Dict[str, List[Tuple[str, int]]]) -> str:
    """
    Create a temporary folder structure with organized SVGs.
    Places all logic.svg files directly in category folders with unique names.
    
    Args:
        svg_files: Dictionary with categorized SVG files
    
    Returns:
        Path to the temporary folder
    """
    # Create temporary folder
    temp_folder = os.path.join(
        os.path.expanduser('~'),
        '.svg_organizer_temp',
        datetime.now().strftime('%Y%m%d_%H%M%S')
    )
    
    try:
        # Create category folders
        copy_count = 0
        for category in ['easy', 'medium', 'hard']:
            category_folder = os.path.join(temp_folder, category)
            os.makedirs(category_folder, exist_ok=True)
            
            # Copy SVG files directly to category folder with unique names
            for idx, (file_path, file_size) in enumerate(svg_files[category], 1):
                try:
                    # Get the parent folder name (the folder containing logic.svg)
                    parent_folder_name = os.path.basename(os.path.dirname(file_path))
                    
                    # Create unique filename: parent_folder_name_index.svg
                    unique_filename = f"{parent_folder_name}_{idx}.svg"
                    
                    # Copy file directly to category folder
                    dest_path = os.path.join(category_folder, unique_filename)
                    shutil.copy2(file_path, dest_path)
                    copy_count += 1
                    
                except Exception as e:
                    st.warning(f"Could not copy {file_path}: {str(e)}")
        
        # Debug: verify files were copied
        total_files = 0
        for root, dirs, files in os.walk(temp_folder):
            total_files += len([f for f in files if f.endswith('.svg')])
        
        st.info(f"✅ Copied {copy_count} files ({total_files} total SVG files in temp folder)")
        
        return temp_folder
    
    except Exception as e:
        st.error(f"Error creating temporary folder: {str(e)}")
        return None


def create_zip_with_structure(temp_folder: str) -> bytes:
    """
    Create a ZIP file from the organized folder structure.
    
    Args:
        temp_folder: Path to the temporary organized folder
    
    Returns:
        ZIP file as bytes
    """
    try:
        zip_buffer = zipfile.ZipFile(os.path.join(temp_folder, 'output.zip'), 'w', zipfile.ZIP_DEFLATED)
        
        # Walk through the temporary folder and add all files
        for root, dirs, files in os.walk(temp_folder):
            for file in files:
                if file != 'output.zip':  # Don't include the zip itself
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, temp_folder)
                    zip_buffer.write(file_path, arcname)
        
        zip_buffer.close()
        
        # Read ZIP file as bytes
        with open(os.path.join(temp_folder, 'output.zip'), 'rb') as f:
            zip_bytes = f.read()
        
        return zip_bytes
    
    except Exception as e:
        st.error(f"Error creating ZIP file: {str(e)}")
        return None


def cleanup_temp_folder(temp_folder: str):
    """
    Delete temporary folder.
    
    Args:
        temp_folder: Path to temporary folder
    """
    try:
        if os.path.exists(temp_folder):
            shutil.rmtree(temp_folder)
    except Exception as e:
        st.warning(f"Could not clean up temporary folder: {str(e)}")


# ============================================================================
# STREAMLIT UI
# ============================================================================

def main():
    st.set_page_config(
        page_title="Logic SVG Organizer",
        page_icon="📁",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("📁 Logic SVG Organizer")
    st.markdown("Organize logic.svg files by size into Easy/Medium/Hard folders and compress to ZIP")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        st.subheader("📊 Size Categories")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Easy", SIZE_CATEGORIES['easy']['description'])
        with col2:
            st.metric("Medium", SIZE_CATEGORIES['medium']['description'])
        st.metric("Hard", SIZE_CATEGORIES['hard']['description'])
        
        st.markdown("---")
        st.info("""
        **How it works:**
        1. Select a folder containing subfolders with logic.svg files
        2. App recursively searches ALL subfolders (any depth)
        3. Finds all logic.svg files regardless of nesting level
        4. Organizes by file size
        5. Creates ZIP with folder structure
        """)
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["📂 Select Folder", "📊 Review & Statistics", "📦 Download ZIP"])
    
    # ========================================================================
    # TAB 1: SELECT FOLDER
    # ========================================================================
    with tab1:
        st.header("Step 1: Select Folder")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            folder_path = st.text_input(
                "Enter folder path containing subfolders with logic.svg:",
                placeholder="Example: C:/Users/username/Documents/SVG_Files",
                help="Each subfolder should contain a logic.svg file"
            )
        
        with col2:
            browse_button = st.button("📂 Browse", key="browse_folder")
        
        if browse_button:
            st.info("Tip: Copy the full path from your file explorer (Ctrl+L in Windows Explorer)")
        
        # Validate folder path
        if folder_path:
            folder_path = folder_path.strip('"').strip()  # Remove quotes if present
            
            if not os.path.exists(folder_path):
                st.error(f"❌ Folder not found: {folder_path}")
                st.stop()
            
            if not os.path.isdir(folder_path):
                st.error(f"❌ Not a folder: {folder_path}")
                st.stop()
            
            st.success(f"✅ Folder found: {folder_path}")
            
            # Show folder contents preview
            with st.expander("📂 Folder Structure Preview", expanded=False):
                try:
                    items = os.listdir(folder_path)
                    if items:
                        for item in items[:10]:  # Show first 10 items
                            item_path = os.path.join(folder_path, item)
                            if os.path.isdir(item_path):
                                st.write(f"📁 {item}/")
                            else:
                                size = os.path.getsize(item_path)
                                st.write(f"📄 {item} ({format_size(size)})")
                        if len(items) > 10:
                            st.caption(f"... and {len(items) - 10} more items")
                    else:
                        st.write("(Empty folder)")
                except Exception as e:
                    st.error(f"Could not read folder: {str(e)}")
            
            # Scan for logic.svg files
            st.markdown("---")
            scan_button = st.button("🔍 Scan for logic.svg Files", use_container_width=True, type="primary")
            
            if scan_button:
                with st.spinner("🔍 Scanning folders for logic.svg files..."):
                    svg_files = find_svg_files(folder_path)
                    
                    # Store in session state
                    st.session_state.folder_path = folder_path
                    st.session_state.svg_files = svg_files
                    
                    # Show results
                    st.success("✅ Scan complete!")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Easy (<100KB)", len(svg_files['easy']))
                    with col2:
                        st.metric("Medium (100-300KB)", len(svg_files['medium']))
                    with col3:
                        st.metric("Hard (≥300KB)", len(svg_files['hard']))
                    with col4:
                        total = len(svg_files['easy']) + len(svg_files['medium']) + len(svg_files['hard'])
                        st.metric("Total SVGs", total)
                    
                    # Show detailed results
                    st.markdown("---")
                    st.subheader("📋 Found Logic SVG Files")
                    
                    if total > 0:
                        # Show which folders have logic.svg
                        with st.expander("📂 Folder Details", expanded=True):
                            for category in ['easy', 'medium', 'hard']:
                                if svg_files[category]:
                                    st.markdown(f"**{category.upper()} Category ({len(svg_files[category])} files):**")
                                    for file_path, file_size in svg_files[category]:
                                        parent_folder = os.path.basename(os.path.dirname(file_path))
                                        st.caption(f"📁 {parent_folder}/ → {format_size(file_size)}")
                    else:
                        st.warning("⚠️ No logic.svg files found in the folder structure")
                        
                        # Debug info
                        with st.expander("🔍 Debug Info - Folder Contents", expanded=False):
                            st.write("Checking what's in the folder...")
                            try:
                                for root, dirs, files in os.walk(folder_path):
                                    # Only show first few levels
                                    depth = root[len(folder_path):].count(os.sep)
                                    if depth < 3:
                                        indent = "→ " * depth
                                        st.caption(f"{indent}📁 {os.path.basename(root)}")
                                        for f in files[:5]:  # Show first 5 files
                                            st.caption(f"{indent}  📄 {f}")
                                        if len(files) > 5:
                                            st.caption(f"{indent}  ... and {len(files) - 5} more files")
                            except Exception as e:
                                st.error(f"Error reading folder: {str(e)}")
    
    # ========================================================================
    # TAB 2: REVIEW & STATISTICS
    # ========================================================================
    with tab2:
        st.header("Step 2: Review & Statistics")
        
        if 'svg_files' not in st.session_state:
            st.info("👈 Scan for SVG files in the 'Select Folder' tab first")
        else:
            svg_files = st.session_state.svg_files
            
            # Create tabs for each category
            cat1, cat2, cat3 = st.tabs(["📗 Easy (<100KB)", "📙 Medium (100-300KB)", "📕 Hard (≥300KB)"])
            
            # ================================================================
            # EASY FILES
            # ================================================================
            with cat1:
                easy_files = svg_files['easy']
                st.subheader(f"Easy SVGs ({len(easy_files)} files)")
                
                if easy_files:
                    # Calculate statistics
                    total_size = sum(size for _, size in easy_files)
                    avg_size = total_size / len(easy_files) if easy_files else 0
                    max_size = max(size for _, size in easy_files) if easy_files else 0
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Size", format_size(total_size))
                    with col2:
                        st.metric("Average Size", format_size(avg_size))
                    with col3:
                        st.metric("Largest File", format_size(max_size))
                    
                    # List files
                    st.markdown("**Files:**")
                    
                    # Sort by size descending
                    sorted_files = sorted(easy_files, key=lambda x: x[1], reverse=True)
                    
                    for file_path, file_size in sorted_files:
                        col1, col2, col3 = st.columns([3, 1, 2])
                        with col1:
                            st.caption(f"📄 {os.path.basename(file_path)}")
                        with col2:
                            st.caption(f"{format_size(file_size)}")
                        with col3:
                            st.caption(f"📍 {os.path.dirname(file_path)[-30:]}")
                else:
                    st.info("No easy SVG files found")
            
            # ================================================================
            # MEDIUM FILES
            # ================================================================
            with cat2:
                medium_files = svg_files['medium']
                st.subheader(f"Medium SVGs ({len(medium_files)} files)")
                
                if medium_files:
                    # Calculate statistics
                    total_size = sum(size for _, size in medium_files)
                    avg_size = total_size / len(medium_files) if medium_files else 0
                    max_size = max(size for _, size in medium_files) if medium_files else 0
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Size", format_size(total_size))
                    with col2:
                        st.metric("Average Size", format_size(avg_size))
                    with col3:
                        st.metric("Largest File", format_size(max_size))
                    
                    # List files
                    st.markdown("**Files:**")
                    
                    # Sort by size descending
                    sorted_files = sorted(medium_files, key=lambda x: x[1], reverse=True)
                    
                    for file_path, file_size in sorted_files:
                        col1, col2, col3 = st.columns([3, 1, 2])
                        with col1:
                            st.caption(f"📄 {os.path.basename(file_path)}")
                        with col2:
                            st.caption(f"{format_size(file_size)}")
                        with col3:
                            st.caption(f"📍 {os.path.dirname(file_path)[-30:]}")
                else:
                    st.info("No medium SVG files found")
            
            # ================================================================
            # HARD FILES
            # ================================================================
            with cat3:
                hard_files = svg_files['hard']
                st.subheader(f"Hard SVGs ({len(hard_files)} files)")
                
                if hard_files:
                    # Calculate statistics
                    total_size = sum(size for _, size in hard_files)
                    avg_size = total_size / len(hard_files) if hard_files else 0
                    max_size = max(size for _, size in hard_files) if hard_files else 0
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Size", format_size(total_size))
                    with col2:
                        st.metric("Average Size", format_size(avg_size))
                    with col3:
                        st.metric("Largest File", format_size(max_size))
                    
                    # List files
                    st.markdown("**Files:**")
                    
                    # Sort by size descending
                    sorted_files = sorted(hard_files, key=lambda x: x[1], reverse=True)
                    
                    for file_path, file_size in sorted_files:
                        col1, col2, col3 = st.columns([3, 1, 2])
                        with col1:
                            st.caption(f"📄 {os.path.basename(file_path)}")
                        with col2:
                            st.caption(f"{format_size(file_size)}")
                        with col3:
                            st.caption(f"📍 {os.path.dirname(file_path)[-30:]}")
                else:
                    st.info("No hard SVG files found")
    
    # ========================================================================
    # TAB 3: DOWNLOAD ZIP
    # ========================================================================
    with tab3:
        st.header("Step 3: Download Organized ZIP")
        
        if 'svg_files' not in st.session_state:
            st.info("👈 Scan for SVG files in the 'Select Folder' tab first")
        else:
            svg_files = st.session_state.svg_files
            
            # Check if there are any files
            total_files = len(svg_files['easy']) + len(svg_files['medium']) + len(svg_files['hard'])
            
            if total_files == 0:
                st.error("❌ No SVG files to organize")
                st.stop()
            
            # Show summary
            st.markdown("### 📊 Organization Summary")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Easy", len(svg_files['easy']))
            with col2:
                st.metric("Medium", len(svg_files['medium']))
            with col3:
                st.metric("Hard", len(svg_files['hard']))
            with col4:
                st.metric("Total", total_files)
            
            # Create and download ZIP
            st.markdown("---")
            
            organize_button = st.button(
                "🚀 Create & Download ZIP",
                use_container_width=True,
                type="primary"
            )
            
            if organize_button:
                with st.spinner("📦 Organizing files and creating ZIP..."):
                    # Create temporary folder with organized structure
                    temp_folder = organize_into_temp_folders(svg_files)
                    
                    if temp_folder:
                        # Create ZIP file
                        zip_bytes = create_zip_with_structure(temp_folder)
                        
                        if zip_bytes:
                            st.success("✅ ZIP file created successfully!")
                            
                            # Show ZIP file info
                            zip_size = len(zip_bytes)
                            st.info(f"📦 ZIP Size: {format_size(zip_size)}")
                            
                            # Download button
                            st.download_button(
                                label="📥 Download Organized SVGs (ZIP)",
                                data=zip_bytes,
                                file_name=f"svg_organized_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                                mime="application/zip",
                                use_container_width=True
                            )
                            
                            # Show folder structure info
                            with st.expander("📂 ZIP Structure", expanded=True):
                                st.markdown("""
                                ```
                                svg_organized_YYYYMMDD_HHMMSS.zip
                                ├── easy/
                                │   ├── folder_name_1/
                                │   │   └── logic.svg
                                │   ├── folder_name_2/
                                │   │   └── logic.svg
                                │   └── ...
                                ├── medium/
                                │   ├── folder_name_3/
                                │   │   └── logic.svg
                                │   ├── folder_name_4/
                                │   │   └── logic.svg
                                │   └── ...
                                └── hard/
                                    ├── folder_name_5/
                                    │   └── logic.svg
                                    ├── folder_name_6/
                                    │   └── logic.svg
                                    └── ...
                                ```
                                """)
                            
                            # Cleanup
                            cleanup_temp_folder(temp_folder)
                        else:
                            st.error("❌ Failed to create ZIP file")
                    else:
                        st.error("❌ Failed to organize files")
            
            # Additional info
            st.markdown("---")
            st.markdown("""
            ### 📋 Notes
            - All SVG files are organized into **easy**, **medium**, and **hard** folders
            - Files are categorized by size:
              - **Easy**: < 100 KB (simple, small SVGs)
              - **Medium**: 100 KB - 300 KB (moderate complexity)
              - **Hard**: ≥ 300 KB (complex, large SVGs)
            - ZIP file preserves the original folder structure
            - Original files are not modified
            """)


if __name__ == "__main__":
    main()
