"""
Test script for SVG Batch Anonymizer
Demonstrates the aggressive replacement functionality
"""

import re
import string
import random
from typing import Dict

RANDOM_STRING_LENGTH = 8
USE_ALPHANUMERIC = True

def generate_random_string(length: int = None, prefix: str = "", original_value: str = None) -> str:
    """Generate a random string preserving length and style of original."""
    if original_value:
        target_length = len(original_value)
    elif length:
        target_length = length
    else:
        target_length = 8
    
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
    
    char_set = ""
    if has_upper:
        char_set += string.ascii_uppercase
    if has_lower:
        char_set += string.ascii_lowercase
    if has_digit:
        char_set += string.digits
    
    if not char_set:
        char_set = string.ascii_letters + string.digits
    
    random_part = ''.join(random.choice(char_set) for _ in range(target_length))
    
    return random_part


def is_mixed_case_or_string(value: str) -> bool:
    """Check if a string is mixed case or contains identifiable text."""
    if not value or len(value) < 1:
        return False
    if value.isdigit() or value.isspace() or not any(c.isalnum() for c in value):
        return False
    if len(value) > 100:
        return False
    
    svg_commands = {'m', 'l', 'h', 'v', 'c', 's', 'q', 't', 'a', 'z',
                    'M', 'L', 'H', 'V', 'C', 'S', 'Q', 'T', 'A', 'Z'}
    if value in svg_commands:
        return False
    
    skip_terms = {'preserve', 'none', 'evenodd', 'non-zero', 'bevel', 'miter', 'square',
                  'butt', 'round', 'arial', 'helvetica', 'serif', 'sans-serif', 'monospace',
                  'auto', 'inherit', 'visible', 'hidden', 'bold', 'italic', 'normal',
                  'baseline', 'middle', 'central', 'rgb', 'px', 'em', 'rem', 'pt',
                  'http', 'https', 'ftp', 'data', 'true', 'false', 'left', 'right',
                  'top', 'bottom', 'center', 'start', 'end', 'solid', 'dashed', 'dotted'}
    
    if value.lower() in skip_terms:
        return False
    
    has_upper = any(c.isupper() for c in value)
    has_lower = any(c.islower() for c in value)
    has_digit = any(c.isdigit() for c in value)
    has_underscore = '_' in value or '-' in value
    has_alpha = any(c.isalpha() for c in value)
    
    # AGGRESSIVE MATCHING
    is_mixed = has_upper and has_lower
    is_all_upper = has_upper and not has_lower and has_alpha and len(value) > 1
    is_underscored = has_underscore and has_alpha
    is_combined = has_digit and has_alpha
    
    is_camel = False
    if has_alpha:
        for i in range(1, len(value)-1):
            if value[i].isupper() and value[i-1].islower():
                is_camel = True
                break
    
    is_snake = all(c.islower() or c.isdigit() or c == '_' or c == '-' for c in value) and has_underscore and has_alpha
    
    return is_mixed or is_all_upper or is_underscored or is_combined or is_camel or is_snake


# Test examples
test_strings = [
    "PRCHRG",           # Mixed case - should replace
    "LOW_PWR_MD",       # Underscore with case - should replace
    "clip3",            # Letter + digit - should replace
    "shape001",         # Letter + digit - should replace
    "MySignalName",     # Mixed case - should replace
    "signal_name_1",    # Underscore + digit - should replace
    "Arial",            # Font name - should NOT replace
    "preserve",         # SVG keyword - should NOT replace
    "12345",            # Pure number - should NOT replace
    "m",                # Single letter - should NOT replace
    "M100L200",         # Path command - should NOT replace
    "ProcessBlock",     # Mixed case - should replace
    "interface_Box",    # Mixed + underscore - should replace
]

print("=" * 80)
print("SVG BATCH ANONYMIZER - DETECTION TEST")
print("=" * 80)
print()

print("Testing detection of mixed-case and string identifiers:\n")

for test_str in test_strings:
    should_replace = is_mixed_case_or_string(test_str)
    status = "✓ REPLACE" if should_replace else "✗ SKIP"
    print(f"{status:12} | '{test_str:20}'")

print()
print("=" * 80)
print("EXAMPLE REPLACEMENTS:")
print("=" * 80)
print()

# Create sample replacements
replacements = {}
for test_str in test_strings:
    if is_mixed_case_or_string(test_str):
        replacements[test_str] = generate_random_string(original_value=test_str)

for original, random_name in replacements.items():
    print(f"  '{original:20}' ({len(original)} chars) → '{random_name:20}' ({len(random_name)} chars)")

print()
print("=" * 80)
print("BEFORE AND AFTER EXAMPLE:")
print("=" * 80)
print()

sample_svg = '''<ns0:g clip-path="url(#clip3)" fill="#ffffff">
    <ns0:path id="shape001" d="M0,0 L663,0 L663,850.5 L0,850.5 L0,0 z" />
</ns0:g>
<ns0:text fill="#000000" id="label_1" font-family="Arial">LOW_PWR_MD</ns0:text>
<ns0:text>PRCHRG</ns0:text>
<ns0:text>ProcessBlock</ns0:text>'''

print("BEFORE:")
print(sample_svg)
print()

# Apply replacements
modified = sample_svg
for original, replacement in replacements.items():
    escaped = re.escape(original)
    modified = re.sub(rf'id="{escaped}"', f'id="{replacement}"', modified)
    modified = re.sub(rf'url\(#{escaped}\)', f'url(#{replacement})', modified)
    modified = re.sub(rf'>({escaped})<', f'>{replacement}<', modified)
    modified = re.sub(rf'\b{escaped}\b', replacement, modified)
