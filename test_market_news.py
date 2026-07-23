"""Test script for market news API endpoint"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

async def test_market_news():
    """Test the market news functionality"""
    print("=" * 60)
    print("Testing Market News API")
    print("=" * 60)
    
    from src.content_generation.web_research_engine import WebResearchEngine
    
    engine = WebResearchEngine()
    
    query = "Latest Mergers and Acquisitions deals and news India"
    print(f"\n🔍 Searching for: {query}")
    
    try:
        results = await engine.search_duckduckgo(query, num_results=5)
        
        print(f"\n✅ Found {len(results)} results:\n")
        
        for i, r in enumerate(results, 1):
            print(f"{i}. {r.get('title', 'No title')}")
            print(f"   URL: {r.get('url', 'No URL')}")
            print(f"   Snippet: {r.get('snippet', 'No snippet')[:100]}...")
            print()
        
        await engine.close()
        
    except Exception as e:
        import traceback
        print(f"\n❌ Error: {e}")
        print(traceback.format_exc())
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_market_news())
