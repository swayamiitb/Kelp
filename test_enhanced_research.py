#!/usr/bin/env python3
"""
Test Enhanced Janus Researcher
Tests the fine-tuned web scraper with optimized Janus AI prompts.
"""

import asyncio
import json
import sys

def test_enhanced_researcher():
    """Test the enhanced researcher with a real company."""
    print("=" * 60)
    print("ENHANCED JANUS RESEARCHER TEST")
    print("=" * 60)
    
    try:
        from src.research.enhanced_janus_researcher import EnhancedJanusResearcher
        print("✓ Successfully imported EnhancedJanusResearcher")
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    
    # Initialize researcher
    researcher = EnhancedJanusResearcher()
    print(f"✓ Researcher initialized with Janus endpoint: {researcher.janus_url}")
    
    # Test companies
    test_cases = [
        {"name": "Infosys Limited", "sector": "Technology", "detail": "comprehensive"},
        {"name": "Gati Limited", "sector": "Logistics", "detail": "comprehensive"},
        {"name": "Tata Consultancy Services", "sector": "Technology", "detail": "standard"},
    ]
    
    results = []
    
    for test in test_cases:
        print(f"\n{'='*60}")
        print(f"Testing: {test['name']} ({test['sector']})")
        print(f"{'='*60}")
        
        try:
            # Run research
            result = asyncio.run(researcher.research_company(
                company_name=test['name'],
                sector=test['sector'],
                detail_level=test['detail']
            ))
            
            # Display results
            print(f"\n📊 RESEARCH RESULTS for {test['name']}:")
            print(f"   Confidence: {result.get('confidence', 0) * 100:.1f}%")
            print(f"   Sources: {result.get('source_count', 0)}")
            print(f"   Sector: {result.get('sector', 'Unknown')}")
            
            # Company info
            company = result.get('company', {})
            print(f"\n   📋 Company Description:")
            desc = company.get('description', 'N/A')
            print(f"      {desc[:200]}..." if len(str(desc)) > 200 else f"      {desc}")
            
            # Key metrics
            metrics = company.get('key_metrics', {})
            if metrics:
                print(f"\n   💰 Key Metrics:")
                for key, value in metrics.items():
                    if value and str(value).lower() not in ['null', 'none', 'n/a', '']:
                        print(f"      - {key}: {value}")
            
            # Products
            products = company.get('products_services', [])
            if products:
                print(f"\n   🏭 Products/Services: {', '.join(products[:5])}")
            
            # Competitors
            competitors = company.get('competitors', [])
            if competitors:
                print(f"\n   🏢 Competitors: {', '.join(competitors[:5])}")
            
            # News
            news = result.get('recent_news', [])
            if news:
                print(f"\n   📰 Recent News: {len(news)} items")
                for item in news[:2]:
                    if isinstance(item, dict):
                        print(f"      - {item.get('headline', item)}")
                    else:
                        print(f"      - {item}")
            
            # Market intelligence
            market = result.get('market_intelligence', {})
            if market:
                print(f"\n   📈 Market Intelligence:")
                for key, value in list(market.items())[:3]:
                    print(f"      - {key}: {value}")
            
            results.append({
                "company": test['name'],
                "confidence": result.get('confidence', 0),
                "success": True
            })
            
        except Exception as e:
            print(f"✗ Error testing {test['name']}: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                "company": test['name'],
                "confidence": 0,
                "success": False,
                "error": str(e)
            })
    
    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    
    successful = sum(1 for r in results if r['success'])
    avg_confidence = sum(r['confidence'] for r in results if r['success']) / max(1, successful)
    
    print(f"Tests passed: {successful}/{len(results)}")
    print(f"Average confidence: {avg_confidence * 100:.1f}%")
    
    for r in results:
        status = "✓" if r['success'] else "✗"
        conf = f"{r['confidence'] * 100:.1f}%" if r['success'] else "FAILED"
        print(f"  {status} {r['company']}: {conf}")
    
    return successful == len(results)


def test_smart_queries():
    """Test smart query generation."""
    print("\n" + "=" * 60)
    print("SMART QUERY GENERATION TEST")
    print("=" * 60)
    
    from src.research.enhanced_janus_researcher import EnhancedJanusResearcher
    
    researcher = EnhancedJanusResearcher()
    
    # Test query generation for different sectors
    test_cases = [
        ("Reliance Industries", "Manufacturing"),
        ("Nykaa", "D2C"),
        ("Dr Reddy's", "Pharma"),
    ]
    
    for company, sector in test_cases:
        print(f"\n🔍 Queries for {company} ({sector}):")
        try:
            queries = asyncio.run(researcher.generate_smart_queries(company, sector))
            for i, q in enumerate(queries[:5], 1):
                print(f"   {i}. {q}")
        except Exception as e:
            print(f"   ✗ Error: {e}")


def test_prompt_only_pipeline():
    """Test the full prompt-only pipeline with enhanced research."""
    print("\n" + "=" * 60)
    print("PROMPT-ONLY PIPELINE TEST (with Enhanced Research)")
    print("=" * 60)
    
    from src.prompt_only_pipeline import PromptOnlyPipeline
    
    pipeline = PromptOnlyPipeline()
    
    # Test with a well-known company
    company_name = "Wipro Limited"
    sector = "Technology"
    
    print(f"\n🏢 Testing: {company_name}")
    print(f"   Sector: {sector}")
    
    try:
        # Research phase only
        context = asyncio.run(pipeline.research_company(company_name, sector))
        
        print(f"\n📊 Research Results:")
        print(f"   Confidence: {context.confidence_score * 100:.1f}%")
        print(f"   Sector: {context.sector}")
        print(f"   Products: {len(context.products_services)}")
        print(f"   Metrics: {len(context.key_metrics)}")
        print(f"   News: {len(context.recent_news)}")
        print(f"   Sources: {len(context.web_sources)}")
        
        # Show key metrics
        if context.key_metrics:
            print(f"\n   💰 Key Metrics Found:")
            for key, value in context.key_metrics.items():
                if value and str(value).lower() not in ['null', 'none', 'n/a', '']:
                    print(f"      - {key}: {value}")
        
        return context.confidence_score > 0.6
        
    except Exception as e:
        print(f"✗ Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("  KELP - Enhanced Janus Research Engine Test Suite")
    print("=" * 70)
    
    # Run tests
    tests = [
        ("Enhanced Researcher", test_enhanced_researcher),
        ("Smart Queries", test_smart_queries),
        ("Prompt-Only Pipeline", test_prompt_only_pipeline),
    ]
    
    results = []
    for name, test_fn in tests:
        print(f"\n\n{'#' * 70}")
        print(f"# Running: {name}")
        print(f"{'#' * 70}")
        
        try:
            result = test_fn()
            results.append((name, result))
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results.append((name, False))
    
    # Final summary
    print("\n\n" + "=" * 70)
    print("  FINAL TEST RESULTS")
    print("=" * 70)
    
    passed = sum(1 for _, r in results if r)
    print(f"\nPassed: {passed}/{len(results)}")
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    sys.exit(0 if passed == len(results) else 1)
