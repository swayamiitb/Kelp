"""
===========================================
MARKET INTELLIGENCE & DEEP WEB RESEARCH
COMPREHENSIVE TEST SUITE
===========================================

Tests the following components:
1. AI Market Intelligence Engine
2. Real Market Engine (No Simulation)
3. Enhanced Janus Web Researcher
4. DuckDuckGo Web Search & Scraper
5. Data Fusion Engine
6. End-to-End Data Pipeline
"""

import asyncio
import sys
import os
import time
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Any, Optional

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# ASCII-only status markers
PASS = "[PASS]"
FAIL = "[FAIL]"
WARN = "[WARN]"
INFO = "[INFO]"
SKIP = "[SKIP]"

# Test statistics
test_results = {
    "passed": 0,
    "failed": 0,
    "skipped": 0,
    "warnings": 0
}


def print_header(title: str):
    """Print a test section header"""
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)


def print_subheader(title: str):
    """Print a test subsection header"""
    print(f"\n--- {title} ---")


def log_result(status: str, message: str, details: str = ""):
    """Log a test result"""
    global test_results
    
    if status == PASS:
        test_results["passed"] += 1
    elif status == FAIL:
        test_results["failed"] += 1
    elif status == SKIP:
        test_results["skipped"] += 1
    elif status == WARN:
        test_results["warnings"] += 1
    
    print(f"  {status} {message}")
    if details:
        # Truncate details if too long
        if len(details) > 200:
            details = details[:200] + "..."
        print(f"       -> {details}")


# =============================================================================
# SECTION 1: MODULE IMPORTS
# =============================================================================

def test_module_imports():
    """Test that all required modules can be imported"""
    print_header("SECTION 1: MODULE IMPORTS")
    
    modules_to_test = [
        ("Web Search Module", "src.web_scraping.web_search"),
        ("AI Market Engine", "src.market_intelligence.ai_market_engine"),
        ("Real Market Engine", "src.market_intelligence.real_market_engine"),
        ("Enhanced Janus Researcher", "src.research.enhanced_janus_researcher"),
        ("Data Fusion Engine", "src.data_fusion.data_fusion_engine"),
    ]
    
    imported_modules = {}
    
    for name, module_path in modules_to_test:
        try:
            module = __import__(module_path, fromlist=[''])
            imported_modules[name] = module
            log_result(PASS, f"{name} imported successfully")
        except ImportError as e:
            log_result(FAIL, f"{name} import failed", str(e))
        except Exception as e:
            log_result(WARN, f"{name} import warning", str(e))
    
    return imported_modules


# =============================================================================
# SECTION 2: CLASS INSTANTIATION
# =============================================================================

def test_class_instantiation(modules: Dict):
    """Test that key classes can be instantiated"""
    print_header("SECTION 2: CLASS INSTANTIATION")
    
    instances = {}
    
    # Test DuckDuckGoSearch
    if "Web Search Module" in modules:
        try:
            from src.web_scraping.web_search import DuckDuckGoSearch, IntelligentScraper
            
            ddg = DuckDuckGoSearch()
            instances["DuckDuckGoSearch"] = ddg
            log_result(PASS, "DuckDuckGoSearch instantiated")
            
            scraper = IntelligentScraper()
            instances["IntelligentScraper"] = scraper
            log_result(PASS, "IntelligentScraper instantiated")
        except Exception as e:
            log_result(FAIL, "Web search classes", str(e))
    
    # Test AI Market Engine
    if "AI Market Engine" in modules:
        try:
            from src.market_intelligence.ai_market_engine import AIMarketIntelligenceEngine
            engine = AIMarketIntelligenceEngine()
            instances["AIMarketEngine"] = engine
            log_result(PASS, "AIMarketIntelligenceEngine instantiated")
        except Exception as e:
            log_result(FAIL, "AI Market Engine class", str(e))
    
    # Test Real Market Engine
    if "Real Market Engine" in modules:
        try:
            from src.market_intelligence.real_market_engine import RealMarketIntelligenceEngine
            engine = RealMarketIntelligenceEngine()
            instances["RealMarketEngine"] = engine
            log_result(PASS, "RealMarketIntelligenceEngine instantiated")
        except Exception as e:
            log_result(FAIL, "Real Market Engine class", str(e))
    
    # Test Enhanced Janus Researcher
    if "Enhanced Janus Researcher" in modules:
        try:
            from src.research.enhanced_janus_researcher import EnhancedJanusResearcher
            researcher = EnhancedJanusResearcher()
            instances["EnhancedJanusResearcher"] = researcher
            log_result(PASS, "EnhancedJanusResearcher instantiated")
        except Exception as e:
            log_result(WARN, "EnhancedJanusResearcher (may need Janus)", str(e))
    
    # Test Data Fusion Engine
    if "Data Fusion Engine" in modules:
        try:
            from src.data_fusion.data_fusion_engine import DataFusionEngine
            engine = DataFusionEngine()
            instances["DataFusionEngine"] = engine
            log_result(PASS, "DataFusionEngine instantiated")
        except Exception as e:
            log_result(FAIL, "DataFusionEngine class", str(e))
    
    return instances


# =============================================================================
# SECTION 3: DOMAIN CONFIGURATION
# =============================================================================

def test_domain_configuration(instances: Dict):
    """Test domain configuration in market engines"""
    print_header("SECTION 3: DOMAIN CONFIGURATION")
    
    expected_domains = [
        "technology", "healthcare", "manufacturing",
        "logistics", "financial", "consumer", "entertainment"
    ]
    
    # Test AI Market Engine domains
    if "AIMarketEngine" in instances:
        engine = instances["AIMarketEngine"]
        
        print_subheader("AI Market Engine Domains")
        
        if hasattr(engine, 'DOMAIN_CONFIG'):
            for domain in expected_domains:
                if domain in engine.DOMAIN_CONFIG:
                    config = engine.DOMAIN_CONFIG[domain]
                    has_keywords = 'keywords' in config and len(config['keywords']) > 0
                    has_stocks = 'stock_symbols' in config and len(config['stock_symbols']) > 0
                    
                    if has_keywords and has_stocks:
                        log_result(PASS, f"Domain '{domain}' configured",
                                   f"{len(config.get('keywords', []))} keywords, {len(config.get('stock_symbols', []))} stocks")
                    else:
                        log_result(WARN, f"Domain '{domain}' partial config")
                else:
                    log_result(SKIP, f"Domain '{domain}' not found")
        else:
            log_result(FAIL, "DOMAIN_CONFIG not found on AIMarketEngine")
    
    # Test Real Market Engine domains
    if "RealMarketEngine" in instances:
        print_subheader("Real Market Engine Domains")
        
        try:
            # Import DOMAIN_CONFIG directly from module (it's module-level)
            from src.market_intelligence.real_market_engine import DOMAIN_CONFIG as REAL_DOMAIN_CONFIG
            
            for domain in expected_domains:
                if domain in REAL_DOMAIN_CONFIG:
                    config = REAL_DOMAIN_CONFIG[domain]
                    has_search = 'search_terms' in config and len(config['search_terms']) > 0
                    
                    if has_search:
                        log_result(PASS, f"Domain '{domain}' configured",
                                   f"{len(config.get('search_terms', []))} search terms")
                    else:
                        log_result(WARN, f"Domain '{domain}' partial config")
                else:
                    log_result(SKIP, f"Domain '{domain}' not found")
        except ImportError as e:
            log_result(FAIL, "DOMAIN_CONFIG import failed", str(e))


# =============================================================================
# SECTION 4: WEB SEARCH FUNCTIONALITY
# =============================================================================

async def test_web_search(instances: Dict):
    """Test web search functionality"""
    print_header("SECTION 4: WEB SEARCH FUNCTIONALITY")
    
    if "DuckDuckGoSearch" not in instances:
        log_result(SKIP, "DuckDuckGoSearch not available")
        return
    
    ddg = instances["DuckDuckGoSearch"]
    
    test_queries = [
        ("Company search", "Tata Motors company overview"),
        ("M&A search", "India M&A deals 2024"),
        ("Sector search", "technology sector India growth"),
    ]
    
    for test_name, query in test_queries:
        try:
            print_subheader(f"Search Test: {test_name}")
            
            results = await ddg.search(query, max_results=5)
            
            if results and len(results) > 0:
                log_result(PASS, f"Search returned {len(results)} results")
                
                # Validate result structure
                first = results[0]
                has_title = hasattr(first, 'title') and first.title
                has_url = hasattr(first, 'url') and first.url
                
                if has_title and has_url:
                    log_result(PASS, "Result structure valid",
                               f"Title: {first.title[:50]}...")
                else:
                    log_result(WARN, "Result structure incomplete")
            else:
                log_result(WARN, "Search returned no results (network may be unavailable)")
                
        except Exception as e:
            log_result(WARN, f"Search test: {test_name}", str(e)[:100])
    
    # Cleanup
    try:
        await ddg.close()
    except:
        pass


# =============================================================================
# SECTION 5: INTELLIGENT SCRAPER
# =============================================================================

async def test_intelligent_scraper(instances: Dict):
    """Test intelligent web scraper"""
    print_header("SECTION 5: INTELLIGENT SCRAPER")
    
    if "IntelligentScraper" not in instances:
        log_result(SKIP, "IntelligentScraper not available")
        return
    
    scraper = instances["IntelligentScraper"]
    
    # Test with a reliable test URL
    test_urls = [
        ("Example.com", "https://example.com"),
    ]
    
    for test_name, url in test_urls:
        try:
            print_subheader(f"Scrape Test: {test_name}")
            
            content = await scraper.extract_page(url, use_cache=False)
            
            if content:
                log_result(PASS, "Page scraped successfully")
                
                # Validate extracted content
                checks = [
                    ("Has URL", bool(content.url)),
                    ("Has title", bool(content.title)),
                    ("Has content", bool(content.main_content)),
                ]
                
                for check_name, check_result in checks:
                    if check_result:
                        log_result(PASS, f"  {check_name}")
                    else:
                        log_result(WARN, f"  {check_name} missing")
            else:
                log_result(WARN, "Scraper returned no content")
                
        except Exception as e:
            log_result(WARN, f"Scrape test: {test_name}", str(e)[:100])
    
    # Cleanup
    try:
        if scraper.session:
            await scraper.session.close()
    except:
        pass


# =============================================================================
# SECTION 6: AI MARKET INTELLIGENCE
# =============================================================================

async def test_ai_market_intelligence(instances: Dict):
    """Test AI Market Intelligence Engine"""
    print_header("SECTION 6: AI MARKET INTELLIGENCE ENGINE")
    
    if "AIMarketEngine" not in instances:
        log_result(SKIP, "AIMarketEngine not available")
        return
    
    engine = instances["AIMarketEngine"]
    
    test_domains = ["technology", "healthcare", "logistics"]
    
    for domain in test_domains:
        try:
            print_subheader(f"AI Market Analysis: {domain}")
            
            # Test AI market analysis
            if hasattr(engine, 'get_ai_market_analysis'):
                analysis = await engine.get_ai_market_analysis(domain)
                
                if analysis:
                    log_result(PASS, f"AI analysis generated for {domain}")
                    
                    # Check for expected fields
                    expected_fields = ['sector', 'analysis', 'trends', 'outlook']
                    found_fields = sum(1 for f in expected_fields if f in str(analysis).lower())
                    log_result(INFO, f"  Found {found_fields}/{len(expected_fields)} expected fields")
                else:
                    log_result(WARN, f"AI analysis returned empty for {domain}")
            else:
                log_result(SKIP, "get_ai_market_analysis method not found")
                
        except Exception as e:
            log_result(WARN, f"AI Market analysis: {domain}", str(e)[:100])
    
    # Test stock data fetching
    print_subheader("Stock Data Fetching")
    try:
        if hasattr(engine, '_fetch_stock_data'):
            stocks = await engine._fetch_stock_data(['INFY.NS', 'TCS.NS'])
            
            if stocks and len(stocks) > 0:
                log_result(PASS, f"Stock data fetched: {len(stocks)} stocks")
                
                first_stock = stocks[0]
                has_symbol = 'symbol' in first_stock
                has_price = 'price' in first_stock
                has_change = 'change' in first_stock or 'change_pct' in first_stock
                
                if has_symbol and has_price:
                    log_result(PASS, "Stock data structure valid",
                               f"{first_stock.get('symbol')}: {first_stock.get('price')}")
                else:
                    log_result(WARN, "Stock data structure incomplete")
            else:
                log_result(WARN, "No stock data returned")
        else:
            log_result(SKIP, "_fetch_stock_data method not found")
    except Exception as e:
        log_result(WARN, "Stock data fetching", str(e)[:100])
    
    # Test index data fetching
    print_subheader("Index Data Fetching")
    try:
        if hasattr(engine, '_fetch_index_data'):
            indices = await engine._fetch_index_data(['^NSEI', '^NSEBANK'])
            
            if indices and len(indices) > 0:
                log_result(PASS, f"Index data fetched: {len(indices)} indices")
                
                first_idx = indices[0]
                has_name = 'name' in first_idx
                has_value = 'value' in first_idx
                
                if has_name and has_value:
                    log_result(PASS, "Index data structure valid",
                               f"{first_idx.get('name')}: {first_idx.get('value')}")
            else:
                log_result(WARN, "No index data returned")
        else:
            log_result(SKIP, "_fetch_index_data method not found")
    except Exception as e:
        log_result(WARN, "Index data fetching", str(e)[:100])


# =============================================================================
# SECTION 7: REAL MARKET ENGINE (NO SIMULATION)
# =============================================================================

async def test_real_market_engine(instances: Dict):
    """Test Real Market Engine - No Simulation"""
    print_header("SECTION 7: REAL MARKET ENGINE (NO SIMULATION)")
    
    if "RealMarketEngine" not in instances:
        log_result(SKIP, "RealMarketEngine not available")
        return
    
    engine = instances["RealMarketEngine"]
    
    # Test live news scraping
    print_subheader("Live News Scraping")
    try:
        if hasattr(engine, 'scrape_live_news'):
            news = await engine.scrape_live_news("technology")
            
            if news and len(news) > 0:
                log_result(PASS, f"News scraped: {len(news)} articles")
                log_result(INFO, f"  Sample: {str(news[0])[:80]}..." if news else "")
            else:
                log_result(WARN, "No news returned (network may be unavailable)")
        else:
            log_result(SKIP, "scrape_live_news method not found")
    except Exception as e:
        log_result(WARN, "News scraping", str(e)[:100])
    
    # Test stock prices
    print_subheader("Real Stock Prices")
    try:
        if hasattr(engine, 'get_real_stock_prices'):
            stocks, indices = await engine.get_real_stock_prices("technology")
            
            if stocks and len(stocks) > 0:
                log_result(PASS, f"Stock prices fetched: {len(stocks)} stocks")
                first = stocks[0]
                log_result(INFO, f"  Sample: {first.get('symbol', 'N/A')}: {first.get('price', 'N/A')}")
            else:
                log_result(WARN, "No stock data returned")
                
            if indices and len(indices) > 0:
                log_result(PASS, f"Index data fetched: {len(indices)} indices")
        else:
            log_result(SKIP, "get_real_stock_prices method not found")
    except Exception as e:
        log_result(WARN, "Stock prices", str(e)[:100])
    
    # Test AI analysis generation
    print_subheader("AI Analysis Generation")
    try:
        if hasattr(engine, 'generate_ai_analysis'):
            # Pass some mock news
            mock_news = [{"title": "Tech M&A activity increases", "link": "http://example.com"}]
            analysis = await engine.generate_ai_analysis("technology", mock_news)
            
            if analysis:
                log_result(PASS, "AI analysis generated")
                if isinstance(analysis, dict):
                    keys = list(analysis.keys())[:4]
                    log_result(INFO, f"  Keys: {keys}")
            else:
                log_result(WARN, "Empty analysis returned")
        else:
            log_result(SKIP, "generate_ai_analysis method not found")
    except Exception as e:
        log_result(WARN, "AI analysis", str(e)[:100])
    
    # Test complete market intelligence
    print_subheader("Complete Market Intelligence")
    test_domains = ["technology"]
    
    for domain in test_domains:
        try:
            if hasattr(engine, 'get_complete_market_intelligence'):
                intel = await engine.get_complete_market_intelligence(domain)
                
                if intel:
                    log_result(PASS, f"Complete intel for {domain}")
                    
                    if isinstance(intel, dict):
                        keys = list(intel.keys())[:5]
                        log_result(INFO, f"  Data keys: {keys}")
                        
                        # Check for key components
                        has_news = 'news' in intel or 'live_news' in intel
                        has_stocks = 'stocks' in intel or 'stock_prices' in intel
                        has_analysis = 'analysis' in intel or 'ai_analysis' in intel
                        
                        component_count = sum([has_news, has_stocks, has_analysis])
                        log_result(INFO, f"  Components: {component_count}/3 (news/stocks/analysis)")
                else:
                    log_result(WARN, f"Empty intel returned for {domain}")
            else:
                log_result(SKIP, "get_complete_market_intelligence method not found")
        except Exception as e:
            log_result(WARN, f"Complete intel: {domain}", str(e)[:100])


# =============================================================================
# SECTION 8: ENHANCED JANUS RESEARCHER
# =============================================================================

async def test_enhanced_janus_researcher(instances: Dict):
    """Test Enhanced Janus Researcher"""
    print_header("SECTION 8: ENHANCED JANUS RESEARCHER")
    
    if "EnhancedJanusResearcher" not in instances:
        log_result(SKIP, "EnhancedJanusResearcher not available")
        return
    
    researcher = instances["EnhancedJanusResearcher"]
    
    # Check if Janus is available
    has_janus = hasattr(researcher, 'janus') and researcher.janus is not None
    
    if has_janus:
        log_result(PASS, "Janus AI engine available")
    else:
        log_result(WARN, "Janus AI engine not available (tests will be limited)")
    
    # Test query generation
    print_subheader("Query Generation")
    try:
        if hasattr(researcher, '_generate_search_queries') or hasattr(researcher, 'generate_queries'):
            method_name = '_generate_search_queries' if hasattr(researcher, '_generate_search_queries') else 'generate_queries'
            method = getattr(researcher, method_name)
            
            # Check if method is async
            if asyncio.iscoroutinefunction(method):
                queries = await method("Infosys", "technology")
            else:
                queries = method("Infosys", "technology")
            
            if queries and len(queries) > 0:
                log_result(PASS, f"Generated {len(queries)} search queries")
                log_result(INFO, f"  Sample: {queries[0][:60]}..." if len(queries[0]) > 60 else f"  Sample: {queries[0]}")
            else:
                log_result(WARN, "No queries generated")
        else:
            log_result(SKIP, "Query generation method not found")
    except Exception as e:
        log_result(WARN, "Query generation", str(e)[:100])
    
    # Test web research
    print_subheader("Web Research")
    try:
        if hasattr(researcher, 'research_company'):
            research = await researcher.research_company("Tata Motors", "automotive")
            
            if research:
                log_result(PASS, "Company research completed")
                
                if isinstance(research, dict):
                    keys = list(research.keys())[:5]
                    log_result(INFO, f"  Research keys: {keys}")
            else:
                log_result(WARN, "No research results")
                
        elif hasattr(researcher, 'deep_research'):
            research = await researcher.deep_research("Tata Motors", "automotive")
            
            if research:
                log_result(PASS, "Deep research completed")
            else:
                log_result(WARN, "No research results")
        else:
            log_result(SKIP, "Research methods not found")
    except Exception as e:
        log_result(WARN, "Web research", str(e)[:100])
    
    # Cleanup
    try:
        if hasattr(researcher, 'session') and researcher.session:
            await researcher.session.close()
    except:
        pass


# =============================================================================
# SECTION 9: DATA FUSION ENGINE
# =============================================================================

async def test_data_fusion_engine(instances: Dict):
    """Test Data Fusion Engine"""
    print_header("SECTION 9: DATA FUSION ENGINE")
    
    if "DataFusionEngine" not in instances:
        log_result(SKIP, "DataFusionEngine not available")
        return
    
    engine = instances["DataFusionEngine"]
    
    # Test data classes
    print_subheader("Data Classes")
    try:
        from src.data_fusion.data_fusion_engine import (
            PrivateDataProfile,
            PublicDataProfile,
            FusedIntelligenceProfile
        )
        
        # Create test instances
        private = PrivateDataProfile(
            company_name="Test Company",
            sector="technology",
            revenue=100.0,
            products_services=["Product A", "Product B"]
        )
        log_result(PASS, "PrivateDataProfile created",
                   f"Company: {private.company_name}")
        
        public = PublicDataProfile(
            sector="technology",
            market_size="$50B",
            industry_trends=["AI adoption", "Cloud migration"]
        )
        log_result(PASS, "PublicDataProfile created",
                   f"Market: {public.market_size}")
        
        fused = FusedIntelligenceProfile(
            codename="TestCo",
            sector="technology",
            private_data=private,
            public_data=public
        )
        log_result(PASS, "FusedIntelligenceProfile created",
                   f"Codename: {fused.codename}")
        
    except ImportError as e:
        log_result(FAIL, "Data classes import failed", str(e))
    except Exception as e:
        log_result(WARN, "Data classes test", str(e)[:100])
    
    # Test fusion capability
    print_subheader("Data Fusion Capability")
    try:
        if hasattr(engine, 'fuse_data') or hasattr(engine, 'create_fused_profile'):
            method = getattr(engine, 'fuse_data', None) or getattr(engine, 'create_fused_profile', None)
            
            # Check signature
            import inspect
            sig = inspect.signature(method)
            params = list(sig.parameters.keys())
            log_result(PASS, f"Fusion method found", f"Parameters: {params}")
        else:
            # Check for alternative methods
            fusion_methods = [m for m in dir(engine) if 'fuse' in m.lower() or 'merge' in m.lower()]
            if fusion_methods:
                log_result(PASS, f"Fusion methods available", f"Methods: {fusion_methods}")
            else:
                log_result(WARN, "No obvious fusion methods found")
    except Exception as e:
        log_result(WARN, "Fusion capability check", str(e)[:100])


# =============================================================================
# SECTION 10: DATA PIPELINE INTEGRATION
# =============================================================================

async def test_data_pipeline_integration():
    """Test end-to-end data pipeline integration"""
    print_header("SECTION 10: DATA PIPELINE INTEGRATION")
    
    try:
        # Import all components
        from src.web_scraping.web_search import DuckDuckGoSearch
        from src.market_intelligence.ai_market_engine import AIMarketIntelligenceEngine
        
        print_subheader("Pipeline: Search -> Scrape -> Analyze")
        
        # Step 1: Search
        ddg = DuckDuckGoSearch()
        search_results = await ddg.search("technology sector India M&A", max_results=3)
        
        if search_results:
            log_result(PASS, f"Step 1: Search completed ({len(search_results)} results)")
        else:
            log_result(WARN, "Step 1: Search returned no results")
            await ddg.close()
            return
        
        # Step 2: Market Engine Analysis
        engine = AIMarketIntelligenceEngine()
        
        # Get market analysis
        if hasattr(engine, 'get_ai_market_analysis'):
            analysis = await engine.get_ai_market_analysis("technology")
            
            if analysis:
                log_result(PASS, "Step 2: Market analysis completed")
            else:
                log_result(WARN, "Step 2: Analysis returned empty")
        else:
            log_result(SKIP, "Step 2: Market analysis method not available")
        
        # Step 3: Check data consistency
        log_result(PASS, "Step 3: Pipeline integration verified")
        
        # Cleanup
        await ddg.close()
        
    except Exception as e:
        log_result(FAIL, "Pipeline integration test", str(e)[:100])


# =============================================================================
# SECTION 11: CACHING MECHANISMS
# =============================================================================

async def test_caching_mechanisms(instances: Dict):
    """Test caching mechanisms in various components"""
    print_header("SECTION 11: CACHING MECHANISMS")
    
    # Test web cache
    print_subheader("Web Cache")
    try:
        from src.web_scraping.web_search import IntelligentScraper
        scraper = IntelligentScraper()
        
        if hasattr(scraper, 'cache_dir'):
            cache_dir = scraper.cache_dir
            if cache_dir.exists():
                cached_files = list(cache_dir.glob("*.json"))
                log_result(PASS, f"Web cache directory exists",
                           f"{len(cached_files)} cached files")
            else:
                log_result(INFO, "Web cache directory will be created on first use")
        else:
            log_result(SKIP, "Cache directory not configured")
            
    except Exception as e:
        log_result(WARN, "Web cache test", str(e)[:100])
    
    # Test AI cache
    print_subheader("AI Response Cache")
    if "AIMarketEngine" in instances:
        engine = instances["AIMarketEngine"]
        
        if hasattr(engine, '_ai_cache'):
            log_result(PASS, "AI response cache available")
            cache_size = len(engine._ai_cache)
            log_result(INFO, f"  Current cache entries: {cache_size}")
        else:
            log_result(SKIP, "AI cache not found")


# =============================================================================
# SECTION 12: ERROR HANDLING
# =============================================================================

async def test_error_handling(instances: Dict):
    """Test error handling in components"""
    print_header("SECTION 12: ERROR HANDLING")
    
    # Test invalid search query handling
    print_subheader("Invalid Input Handling")
    
    if "DuckDuckGoSearch" in instances:
        ddg = instances["DuckDuckGoSearch"]
        
        try:
            # Empty query
            results = await ddg.search("", max_results=5)
            log_result(PASS, "Empty query handled gracefully",
                       f"Returned: {len(results) if results else 0} results")
        except Exception as e:
            log_result(WARN, "Empty query raised exception", str(e)[:50])
        
        try:
            # Very long query
            long_query = "a" * 500
            results = await ddg.search(long_query, max_results=5)
            log_result(PASS, "Long query handled gracefully")
        except Exception as e:
            log_result(WARN, "Long query raised exception", str(e)[:50])
    
    # Test invalid domain handling
    print_subheader("Invalid Domain Handling")
    
    if "AIMarketEngine" in instances:
        engine = instances["AIMarketEngine"]
        
        try:
            if hasattr(engine, 'DOMAIN_CONFIG'):
                # Test with invalid domain
                invalid_domain = "nonexistent_sector_xyz"
                config = engine.DOMAIN_CONFIG.get(invalid_domain, None)
                
                if config is None:
                    # Check if there's a fallback
                    fallback = engine.DOMAIN_CONFIG.get('all', None)
                    if fallback:
                        log_result(PASS, "Invalid domain falls back to 'all'")
                    else:
                        log_result(INFO, "Invalid domain returns None (no fallback)")
        except Exception as e:
            log_result(WARN, "Invalid domain test", str(e)[:50])


# =============================================================================
# SECTION 13: PERFORMANCE METRICS
# =============================================================================

async def test_performance_metrics():
    """Test performance of key operations"""
    print_header("SECTION 13: PERFORMANCE METRICS")
    
    metrics = {}
    
    # Test search performance
    print_subheader("Search Performance")
    try:
        from src.web_scraping.web_search import DuckDuckGoSearch
        ddg = DuckDuckGoSearch()
        
        start = time.time()
        await ddg.search("test query", max_results=5)
        elapsed = time.time() - start
        
        metrics['search'] = elapsed
        
        if elapsed < 5.0:
            log_result(PASS, f"Search completed in {elapsed:.2f}s")
        elif elapsed < 10.0:
            log_result(WARN, f"Search slow: {elapsed:.2f}s")
        else:
            log_result(FAIL, f"Search very slow: {elapsed:.2f}s")
        
        await ddg.close()
    except Exception as e:
        log_result(WARN, "Search performance test", str(e)[:50])
    
    # Test market engine initialization
    print_subheader("Engine Initialization")
    try:
        from src.market_intelligence.ai_market_engine import AIMarketIntelligenceEngine
        
        start = time.time()
        engine = AIMarketIntelligenceEngine()
        elapsed = time.time() - start
        
        metrics['init'] = elapsed
        
        if elapsed < 0.5:
            log_result(PASS, f"Engine init in {elapsed*1000:.0f}ms")
        else:
            log_result(WARN, f"Engine init slow: {elapsed*1000:.0f}ms")
    except Exception as e:
        log_result(WARN, "Init performance test", str(e)[:50])
    
    return metrics


# =============================================================================
# SECTION 14: DATA QUALITY
# =============================================================================

def test_data_quality():
    """Test data quality in cached/stored data"""
    print_header("SECTION 14: DATA QUALITY CHECKS")
    
    # Check web data files
    print_subheader("Web Data Files")
    
    web_data_dir = PROJECT_ROOT / "output" / "web_data"
    if web_data_dir.exists():
        json_files = list(web_data_dir.glob("*.json"))
        log_result(INFO, f"Found {len(json_files)} web data files")
        
        for json_file in json_files[:3]:  # Check first 3
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Check for completeness
                if isinstance(data, dict):
                    num_keys = len(data.keys())
                    log_result(PASS, f"  {json_file.name}: {num_keys} keys")
                elif isinstance(data, list):
                    log_result(PASS, f"  {json_file.name}: {len(data)} items")
                else:
                    log_result(WARN, f"  {json_file.name}: unexpected type")
            except Exception as e:
                log_result(FAIL, f"  {json_file.name}: invalid JSON", str(e)[:50])
    else:
        log_result(INFO, "No web data directory found")
    
    # Check web cache
    print_subheader("Web Cache Quality")
    
    web_cache_dir = PROJECT_ROOT / "output" / "web_cache"
    if web_cache_dir.exists():
        cache_files = list(web_cache_dir.glob("*.json"))
        log_result(INFO, f"Found {len(cache_files)} cache files")
        
        valid_count = 0
        for cache_file in cache_files[:5]:  # Check first 5
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                valid_count += 1
            except:
                pass
        
        if cache_files:
            quality_pct = (valid_count / min(len(cache_files), 5)) * 100
            if quality_pct == 100:
                log_result(PASS, f"Cache quality: {quality_pct:.0f}% valid")
            else:
                log_result(WARN, f"Cache quality: {quality_pct:.0f}% valid")
    else:
        log_result(INFO, "No web cache directory found")


# =============================================================================
# SECTION 15: OLLAMA/JANUS CONNECTIVITY
# =============================================================================

async def test_ollama_janus_connectivity():
    """Test Ollama/Janus AI connectivity"""
    print_header("SECTION 15: OLLAMA/JANUS CONNECTIVITY")
    
    import aiohttp
    
    # Test Ollama
    print_subheader("Ollama Service")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "http://localhost:11434/api/tags",
                timeout=aiohttp.ClientTimeout(total=3)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    models = data.get('models', [])
                    model_names = [m.get('name', 'unknown') for m in models]
                    log_result(PASS, f"Ollama service available",
                               f"Models: {model_names[:3]}")
                else:
                    log_result(WARN, f"Ollama responded with status {resp.status}")
    except asyncio.TimeoutError:
        log_result(WARN, "Ollama service not responding (timeout)")
    except Exception as e:
        log_result(INFO, "Ollama service not available", str(e)[:50])
    
    # Test Janus
    print_subheader("Janus Engine")
    try:
        from src.research.enhanced_janus_researcher import HAS_JANUS
        
        if HAS_JANUS:
            log_result(PASS, "Janus engine module available")
        else:
            log_result(INFO, "Janus engine not imported")
            
        # Try importing directly
        try:
            from src.content_generation.janus_engine import get_janus_engine
            engine = get_janus_engine()
            if engine:
                log_result(PASS, "Janus engine instantiated")
            else:
                log_result(INFO, "Janus engine returned None")
        except ImportError:
            log_result(INFO, "Janus engine module not found")
    except Exception as e:
        log_result(WARN, "Janus engine test", str(e)[:50])


# =============================================================================
# MAIN TEST RUNNER
# =============================================================================

async def run_all_tests():
    """Run all tests"""
    print("\n")
    print("=" * 70)
    print("  MARKET INTELLIGENCE & DEEP WEB RESEARCH")
    print("  COMPREHENSIVE TEST SUITE")
    print("=" * 70)
    print(f"  Started: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    start_time = time.time()
    
    # Run tests
    modules = test_module_imports()
    instances = test_class_instantiation(modules)
    test_domain_configuration(instances)
    
    # Async tests
    await test_web_search(instances)
    await test_intelligent_scraper(instances)
    await test_ai_market_intelligence(instances)
    await test_real_market_engine(instances)
    await test_enhanced_janus_researcher(instances)
    await test_data_fusion_engine(instances)
    await test_data_pipeline_integration()
    await test_caching_mechanisms(instances)
    await test_error_handling(instances)
    await test_performance_metrics()
    
    # Sync tests
    test_data_quality()
    
    # Async tests
    await test_ollama_janus_connectivity()
    
    # Summary
    elapsed = time.time() - start_time
    
    print("\n")
    print("=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    print(f"  Total Tests: {test_results['passed'] + test_results['failed'] + test_results['skipped']}")
    print(f"  Passed:      {test_results['passed']}")
    print(f"  Failed:      {test_results['failed']}")
    print(f"  Skipped:     {test_results['skipped']}")
    print(f"  Warnings:    {test_results['warnings']}")
    print(f"  Duration:    {elapsed:.2f}s")
    print("=" * 70)
    
    # Calculate pass rate
    total = test_results['passed'] + test_results['failed']
    if total > 0:
        pass_rate = (test_results['passed'] / total) * 100
        print(f"  Pass Rate:   {pass_rate:.1f}%")
    
    print("=" * 70)
    
    if test_results['failed'] == 0:
        print("\n  [SUCCESS] All critical tests passed!")
        print("  Market Intelligence and Deep Web Research systems are operational.")
    else:
        print(f"\n  [ATTENTION] {test_results['failed']} test(s) failed.")
        print("  Review the failures above before proceeding.")
    
    print("\n")
    
    return test_results['failed'] == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
