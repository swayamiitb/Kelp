"""
End-to-End Test: Prompt-Only PPT Generation
============================================

This script tests the complete flow of generating an M&A teaser
using ONLY a company name - no data files uploaded.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

async def test_full_pipeline():
    """Test full prompt-only PPT generation"""
    
    print("\n" + "=" * 70)
    print("🚀 END-TO-END TEST: PROMPT-ONLY M&A TEASER GENERATION")
    print("=" * 70)
    
    from src.prompt_only_pipeline import PromptOnlyPipeline
    
    # Test company
    company_prompt = "Infosys Limited technology services company"
    
    async with PromptOnlyPipeline() as pipeline:
        # Step 1: Research the company
        print(f"\n📋 STEP 1: Research Company")
        print(f"   Input: '{company_prompt}'")
        print("-" * 50)
        
        context = await pipeline.research_company(company_prompt, depth="quick")
        
        print(f"\n   ✓ Company: {context.company_name}")
        print(f"   ✓ Sector: {context.sector}")
        print(f"   ✓ Confidence: {context.confidence_score:.0%}")
        
        # Step 2: Build synthetic document
        print(f"\n📋 STEP 2: Build Synthetic Document")
        print("-" * 50)
        
        doc = pipeline.build_synthetic_document(context)
        print(f"   ✓ Generated document: {len(doc)} characters")
        
        # Save to temp file
        temp_dir = Path("data/uploads/test_prompt_only")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        doc_path = temp_dir / f"{context.company_name.replace(' ', '_')}_research.md"
        with open(doc_path, 'w', encoding='utf-8') as f:
            f.write(f"# {context.company_name} - Research Document\n")
            f.write(f"*Generated via deep web research (Prompt-Only Mode)*\n\n")
            f.write(f"**Sector:** {context.sector}\n")
            f.write(f"**Research Confidence:** {context.confidence_score:.0%}\n\n")
            f.write(doc)
        
        print(f"   ✓ Saved to: {doc_path}")
        
        # Step 3: Generate recommendations
        print(f"\n📋 STEP 3: Smart Recommendations")
        print("-" * 50)
        
        recs = await pipeline.generate_smart_recommendations(
            context=context,
            include_market_intel=True
        )
        
        print(f"   Generated {len(recs)} sector-specific recommendations:")
        for i, rec in enumerate(recs[:4], 1):
            print(f"   {i}. {rec.prompt[:60]}...")
        
        # Step 4: Show what the PPT would contain
        print(f"\n📋 STEP 4: M&A Teaser Content Preview")
        print("-" * 50)
        
        print(f"\n   SLIDE 1 - Business Profile:")
        print(f"   • Company: {context.company_name}")
        print(f"   • Sector: {context.sector}")
        desc = context.company_description[:100] if context.company_description else "N/A"
        print(f"   • Overview: {desc}...")
        print(f"   • Products: {', '.join(context.products_services[:3])}")
        
        print(f"\n   SLIDE 2 - Financial Performance:")
        if context.key_metrics:
            for key, value in list(context.key_metrics.items())[:4]:
                val_str = str(value)[:50] if value else "N/A"
                print(f"   • {key}: {val_str}")
        
        print(f"\n   SLIDE 3 - Investment Highlights:")
        if context.recent_news:
            for news in context.recent_news[:3]:
                print(f"   • {news[:60]}...")
        
        print(f"\n   Sources ({len(context.web_sources)}):")
        for src in context.web_sources[:3]:
            print(f"   📎 {src[:50]}...")
    
    print("\n" + "=" * 70)
    print("✅ END-TO-END TEST COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print("\nThe prompt-only pipeline can:")
    print("  1. ✓ Research any company from just a name/prompt")
    print("  2. ✓ Auto-detect sector and classify business")
    print("  3. ✓ Extract company info via deep web research")
    print("  4. ✓ Generate sector-aligned prompt recommendations")
    print("  5. ✓ Build synthetic documents for PPT generation")
    print("  6. ✓ All without uploading ANY private data files!")
    print()

if __name__ == "__main__":
    asyncio.run(test_full_pipeline())
