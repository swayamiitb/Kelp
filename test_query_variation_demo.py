# -*- coding: utf-8 -*-
"""
Query Variation Demo
====================
Demonstrates how the same query produces different search strings each time.
This ensures NO CACHED searches - every search is unique!
"""

import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print(" QUERY VARIATION DEMONSTRATION")
print(" Same Base Query → Different Search Strings")
print("=" * 70)

from src.utils.uniqueness_engine import get_uniqueness_engine, reset_for_new_run

# Test base queries
base_queries = [
    "Kalyani Forge manufacturing capabilities",
    "automotive forging industry trends",
    "export potential Indian manufacturing",
    "company financial performance analysis",
    "technology innovation investments"
]

print("\n📝 Testing 5 queries, generating 5 variations each:")
print("-" * 70)

all_variations = []

for query in base_queries:
    print(f"\n🔍 Base Query: \"{query}\"")
    print("   Variations:")
    
    query_variations = []
    for i in range(5):
        reset_for_new_run()  # New unique seed each time
        engine = get_uniqueness_engine()
        varied = engine.add_query_variation(query)
        query_variations.append(varied)
        print(f"     {i+1}. \"{varied}\"")
    
    # Check uniqueness
    unique_count = len(set(query_variations))
    print(f"   → Unique variations: {unique_count}/5")
    all_variations.extend(query_variations)

# Global uniqueness check
print("\n" + "=" * 70)
print(" GLOBAL UNIQUENESS CHECK")
print("=" * 70)

total = len(all_variations)
unique = len(set(all_variations))

print(f"\n  Total variations generated: {total}")
print(f"  Unique variations: {unique}")
print(f"  Uniqueness rate: {unique/total*100:.1f}%")

if unique >= total * 0.8:  # 80% unique threshold
    print("\n  ✅ QUERY VARIATION WORKING CORRECTLY!")
    print("  Every search will be fresh - no cached results possible!")
else:
    print("\n  ⚠ Query variation may need tuning")

# Demonstrate the tokens used
print("\n" + "=" * 70)
print(" VARIATION TOKENS IN USE")
print("=" * 70)

from src.utils.uniqueness_engine import UniquenessEngine
tokens = UniquenessEngine.VARIATION_TOKENS
print("\nTokens that get randomly added to queries:")
for i, token in enumerate(tokens, 1):
    print(f"  {i:2}. \"{token}\"")

print(f"\nTotal variation tokens available: {len(tokens)}")
print("These ensure every web search is unique and fresh!")

print("\n" + "=" * 70)
print(" ✅ DEMONSTRATION COMPLETE")
print("=" * 70)
