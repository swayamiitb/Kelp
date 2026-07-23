"""Test anonymization quality in generated PPTs"""
from pptx import Presentation
import glob
import os

# Find most recent PPT
ppt_files = glob.glob('output/v5_enhanced/*.pptx')
if not ppt_files:
    print('No PPT files found')
    exit()

latest_ppt = max(ppt_files, key=os.path.getmtime)
print(f'Analyzing: {latest_ppt}')

prs = Presentation(latest_ppt)

# ALL company names from test data packs (should NOT appear in blind teaser)
company_names = [
    # Kalyani Forge
    'Kalyani', 'Forge', 'Kalyani Forge', 
    # Centum Electronics
    'Centum', 
    # Connplex Cinemas
    'Connplex', 
    # Gati
    'Gati', 'Allcargo',
    # Ind Swift
    'Ind Swift', 'IndSwift',
    # Ksolves
    'Ksolves',
    # Generic identifiers that might leak
    'Ltd', 'Limited', 'Pvt', 'Private'  # Only flag if preceded by company name
]

# Names that are OK (common words)
ok_words = ['Ltd', 'Limited', 'Pvt', 'Private']  # These alone are fine

found_leaks = []

for slide_idx, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text:
            text = shape.text
            for name in company_names:
                if name in ok_words:
                    continue  # Skip generic suffixes
                if name.lower() in text.lower():
                    # Check it's not a false positive (like "forge" in "forged")
                    import re
                    pattern = r'\b' + re.escape(name) + r'\b'
                    if re.search(pattern, text, re.IGNORECASE):
                        found_leaks.append({
                            'slide': slide_idx,
                            'company': name,
                            'context': text[:100]
                        })

if found_leaks:
    print(f'\n❌ ANONYMIZATION FAILURE - Found {len(found_leaks)} company name leaks:')
    for leak in found_leaks:
        print(f'  Slide {leak["slide"]}: "{leak["company"]}" in: {leak["context"]}...')
else:
    print('\n✅ ANONYMIZATION SUCCESS - No company names found in slides')

# Also check for "Confidential" footer
has_confidential = False
for slide in prs.slides:
    for shape in slide.shapes:
        if hasattr(shape, 'text') and 'confidential' in shape.text.lower():
            has_confidential = True
            break

print(f'Confidential footer: {"YES" if has_confidential else "NO"}')
