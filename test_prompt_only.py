"""
Test script for Prompt-Only Pipeline
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.prompt_only_pipeline import PromptOnlyPipeline, get_smart_recommendations

async def test_research():
    print("=" * 60)
    print("TEST 1: Research Company via Prompt Only")
    print("=" * 60)
    
    pipeline = PromptOnlyPipeline()
    
    context = await pipeline.research_company(
        "Gati Limited logistics India",
        depth="quick"
    )
    
    print(f"\nRESULTS:")
    print(f"  Company: {context.company_name}")
    print(f"  Sector: {context.sector}")
    print(f"  Description: {context.company_description[:150] if context.company_description else 'None'}...")
    print(f"  Products: {context.products_services[:4]}")
    print(f"  Metrics: {list(context.key_metrics.keys()) if context.key_metrics else 'None'}")
    print(f"  Confidence: {context.confidence_score:.0%}")
    print(f"  Sources: {len(context.web_sources)} web sources")
    
    # Build synthetic document
    doc = pipeline.build_synthetic_document(context)
    print(f"\n  Synthetic Document: {len(doc)} characters")
    print(f"  Preview:\n{doc[:400]}...")
    
    return context

async def test_recommendations():
    print("\n" + "=" * 60)
    print("TEST 2: Smart Prompt Recommendations")
    print("=" * 60)
    
    recs = await get_smart_recommendations(
        sector="Logistics",
        company_context="Gati Limited",
        current_prompt="growth potential"
    )
    
    print(f"\nGenerated {len(recs)} recommendations:\n")
    for i, rec in enumerate(recs[:6], 1):
        prompt = rec["prompt"]
        category = rec["category"]
        slides = rec["slide_impact"]
        rationale = rec["rationale"][:50] if rec.get("rationale") else ""
        
        print(f"{i}. {prompt}")
        print(f"   Category: {category} | Slides: {', '.join(slides)}")
        print(f"   Why: {rationale}...")
        print()

async def test_sector_recommendations():
    print("\n" + "=" * 60)
    print("TEST 3: Sector-Specific Recommendations")
    print("=" * 60)
    
    sectors = ["Manufacturing", "D2C", "Pharma", "Technology"]
    
    for sector in sectors:
        recs = await get_smart_recommendations(sector=sector)
        print(f"\n{sector}:")
        for rec in recs[:3]:
            print(f"  • {rec['prompt']}")

async def main():
    print("\n" + "=" * 60)
    print("PROMPT-ONLY PIPELINE TEST SUITE")
    print("=" * 60 + "\n")
    
    # Run tests
    await test_research()
    await test_recommendations()
    await test_sector_recommendations()
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
