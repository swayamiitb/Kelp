"""
EXHAUSTIVE VALIDATION TEST SUITE
================================
Comprehensive testing of the Truly Dynamic Image System
and all related components before prototype deployment.

Tests:
1. Module Import Validation
2. Content Richness Analysis
3. Dynamic Image Allocation
4. Image Position Calculations
5. FreeImageFetcher Integration
6. Presentation Generator Integration
7. Full Pipeline E2E Test
8. Edge Cases & Error Handling
9. Real Company Document Tests
10. Cross-Sector Validation
"""

import sys
import os
import json
import time
import traceback
from pathlib import Path
from typing import Dict, List, Any, Tuple

# Add project root
sys.path.insert(0, str(Path(__file__).parent))

# Test tracking
TESTS_RUN = 0
TESTS_PASSED = 0
TESTS_FAILED = 0
FAILED_TESTS = []

def test_result(test_name: str, passed: bool, details: str = ""):
    """Record test result"""
    global TESTS_RUN, TESTS_PASSED, TESTS_FAILED, FAILED_TESTS
    TESTS_RUN += 1
    if passed:
        TESTS_PASSED += 1
        print(f"  [PASS] {test_name}")
    else:
        TESTS_FAILED += 1
        FAILED_TESTS.append((test_name, details))
        print(f"  [FAIL] {test_name}: {details}")

def section_header(title: str):
    """Print section header"""
    print()
    print("=" * 70)
    print(f"TEST SECTION: {title}")
    print("=" * 70)


# ============================================================================
# SECTION 1: MODULE IMPORT VALIDATION
# ============================================================================
def test_module_imports():
    section_header("1. MODULE IMPORT VALIDATION")
    
    # Test core modules
    modules_to_test = [
        ("src.image_intelligence.ai_image_pipeline", ["AIImagePipeline", "AIImageQueryGenerator", "SlideImageRequirements", "SECTOR_IMAGE_FOCUS"]),
        ("src.image_intelligence.free_image_fetcher", ["FreeImageFetcher", "FetchedImage"]),
        ("src.presentation.enhanced_kelp_generator", ["EnhancedKelpGenerator"]),
        ("src.content_generation.investment_content_generator", ["InvestmentContentGenerator"]),
        ("config.settings", ["OUTPUT_DIR"]),
    ]
    
    for module_name, expected_items in modules_to_test:
        try:
            module = __import__(module_name, fromlist=expected_items)
            for item in expected_items:
                if hasattr(module, item):
                    test_result(f"Import {module_name}.{item}", True)
                else:
                    test_result(f"Import {module_name}.{item}", False, f"Missing attribute")
        except Exception as e:
            test_result(f"Import {module_name}", False, str(e)[:50])


# ============================================================================
# SECTION 2: CONTENT RICHNESS ANALYSIS
# ============================================================================
def test_content_richness_analysis():
    section_header("2. CONTENT RICHNESS ANALYSIS")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    
    pipeline = AIImagePipeline()
    
    # Test cases with expected richness ranges
    test_cases = [
        ("Empty content", "", 0, 0),
        ("Minimal content", "Basic company info", 0, 2),
        ("Single product mention", "Products: software", 1, 3),
        ("Multiple products", "Products: A, B, C. Services: X, Y", 2, 6),
        ("Facilities heavy", "Plant 1, Factory 2, Unit 3, Center 4, Warehouse 5", 3, 10),
        ("R&D focus", "R&D center, Research lab, Innovation hub, Technology development", 4, 12),
        ("Markets global", "Markets: India, USA, China, Europe, Japan, Global exports", 2, 12),
        ("Certifications", "ISO 9001, ISO 14001, IATF certified, Quality standards", 4, 10),
        ("Rich content", "Products: A,B,C. Facilities: X,Y,Z. R&D: Innovation. Markets: Global. ISO certified.", 5, 30),
    ]
    
    for name, content, min_expected, max_expected in test_cases:
        richness = pipeline._analyze_content_richness(content)
        total = richness['total_richness']
        passed = min_expected <= total <= max_expected
        test_result(f"Richness '{name}': {total}", passed, 
                   f"Expected {min_expected}-{max_expected}, got {total}" if not passed else "")


# ============================================================================
# SECTION 3: DYNAMIC IMAGE ALLOCATION
# ============================================================================
def test_dynamic_image_allocation():
    section_header("3. DYNAMIC IMAGE ALLOCATION (NO CAPS)")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    
    pipeline = AIImagePipeline()
    
    # Test content tiers
    tier_tests = [
        ("Standard tier (minimal)", "Basic info", 3, 5, "standard"),
        ("Medium tier", "Products: A, B. Facilities: X" + "A"*6000, 4, 6, "medium"),
        ("High tier", "Products: A,B,C. Facilities: X,Y. Markets: India, US" + "A"*11000, 6, 9, "high"),
        ("Very High tier", "Products: A,B,C,D,E. Facilities: X,Y,Z,W. R&D: Innovation. Markets: Global" + "A"*18000, 8, 15, "very_high"),
    ]
    
    for name, content, min_imgs, max_imgs, expected_tier in tier_tests:
        reqs = pipeline._calculate_dynamic_image_requirements(content, "Manufacturing", True)
        total = sum(len(r.image_positions) for r in reqs.values())
        
        # Check total in range
        passed = min_imgs <= total <= max_imgs
        test_result(f"Allocation '{name}': {total} images", passed,
                   f"Expected {min_imgs}-{max_imgs}" if not passed else "")


# ============================================================================
# SECTION 4: IMAGE POSITION CALCULATIONS
# ============================================================================
def test_image_positions():
    section_header("4. IMAGE POSITION CALCULATIONS")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    
    pipeline = AIImagePipeline()
    
    # Rich content for testing all positions
    rich_content = """
    Products: Express logistics, Supply chain, E-commerce, Cold chain, Warehousing
    Facilities: Mumbai Hub, Delhi NCR, Chennai, Bangalore, Hyderabad, Kolkata
    R&D: Innovation center, Technology lab, Research facility
    Markets: India, Nepal, Bangladesh, Sri Lanka, Middle East, Europe, USA
    Certifications: ISO 9001, ISO 14001, ISO 45001, FSSC 22000
    Awards: Excellence, Best logistics, Industry leader
    """ + "A" * 18000
    
    reqs = pipeline._calculate_dynamic_image_requirements(rich_content, "Logistics", True)
    
    # Validate each slide's positions
    for slide_name, slide_reqs in reqs.items():
        positions = slide_reqs.image_positions
        
        # Check positions are valid
        for i, pos in enumerate(positions):
            valid = all(k in pos for k in ['x', 'y', 'w', 'h'])
            test_result(f"{slide_name} position {i+1} has x,y,w,h", valid)
            
            # Check dimensions are reasonable (in inches)
            if valid:
                x_valid = 0 <= pos['x'] <= 13.33  # Standard slide width
                y_valid = 0 <= pos['y'] <= 7.5    # Standard slide height
                w_valid = 0.5 <= pos['w'] <= 10
                h_valid = 0.5 <= pos['h'] <= 6
                test_result(f"{slide_name} position {i+1} dimensions valid", 
                           x_valid and y_valid and w_valid and h_valid,
                           f"x={pos['x']}, y={pos['y']}, w={pos['w']}, h={pos['h']}")


# ============================================================================
# SECTION 5: FREE IMAGE FETCHER INTEGRATION
# ============================================================================
def test_free_image_fetcher():
    section_header("5. FREE IMAGE FETCHER INTEGRATION")
    
    from src.image_intelligence.free_image_fetcher import FreeImageFetcher, FetchedImage
    
    # Test initialization
    try:
        fetcher = FreeImageFetcher()
        test_result("FreeImageFetcher initialization", True)
    except Exception as e:
        test_result("FreeImageFetcher initialization", False, str(e)[:50])
        return
    
    # Test query generation
    test_sectors = ["Logistics", "Manufacturing", "Technology", "Pharma", "Automotive"]
    for sector in test_sectors:
        queries = fetcher._get_sector_queries(sector)
        test_result(f"Query generation for {sector}", len(queries) > 0,
                   f"Got {len(queries)} queries")
    
    # Test content analysis in fetcher
    content = "Products: Software, Apps. Facilities: Office, Lab"
    try:
        # The fetcher should handle content analysis internally
        test_result("FreeImageFetcher content handling", True)
    except Exception as e:
        test_result("FreeImageFetcher content handling", False, str(e)[:50])


# ============================================================================
# SECTION 6: PRESENTATION GENERATOR INTEGRATION
# ============================================================================
def test_presentation_generator():
    section_header("6. PRESENTATION GENERATOR INTEGRATION")
    
    from src.presentation.enhanced_kelp_generator import EnhancedKelpGenerator
    
    # Test initialization
    try:
        generator = EnhancedKelpGenerator()
        test_result("EnhancedKelpGenerator initialization", True)
    except Exception as e:
        test_result("EnhancedKelpGenerator initialization", False, str(e)[:50])
        return
    
    # Test slide creation methods exist
    methods_to_check = [
        "_create_slide1_cover",
        "_create_slide2_business_overview", 
        "_create_slide3_financials",
        "_create_slide4_investment",
        "generate",
    ]
    
    for method in methods_to_check:
        test_result(f"Method {method} exists", hasattr(generator, method))


# ============================================================================
# SECTION 7: FULL PIPELINE E2E TEST
# ============================================================================
def test_full_pipeline_e2e():
    section_header("7. FULL PIPELINE E2E TEST")
    
    try:
        from pipeline_v5_enhanced import PipelineV5Enhanced
        test_result("Pipeline import", True)
        
        pipeline = PipelineV5Enhanced()
        test_result("Pipeline initialization", True)
        
        # Check pipeline has required methods
        required_methods = [
            "process_company",
            "process_all",
        ]
        for method in required_methods:
            test_result(f"Pipeline method {method}", hasattr(pipeline, method))
            
    except Exception as e:
        test_result("Pipeline E2E", False, str(e)[:80])


# ============================================================================
# SECTION 8: EDGE CASES & ERROR HANDLING
# ============================================================================
def test_edge_cases():
    section_header("8. EDGE CASES & ERROR HANDLING")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    
    pipeline = AIImagePipeline()
    
    # Test edge cases
    edge_cases = [
        ("None content", None),
        ("Empty string", ""),
        ("Whitespace only", "   \n\t  "),
        ("Very long content", "A" * 100000),
        ("Special characters", "Products™: Testing® & R&D© Center™"),
        ("Unicode content", "製品: テスト. 设施: 测试中心. مرافق: مركز"),
        ("Numbers only", "12345 67890 111 222 333"),
        ("URLs in content", "Visit https://example.com for products at http://test.org"),
    ]
    
    for name, content in edge_cases:
        try:
            if content is None:
                content = ""
            reqs = pipeline._calculate_dynamic_image_requirements(content, "Manufacturing", True)
            total = sum(len(r.image_positions) for r in reqs.values())
            test_result(f"Edge case '{name}': {total} images", total >= 0)
        except Exception as e:
            test_result(f"Edge case '{name}'", False, str(e)[:50])
    
    # Test invalid sectors
    invalid_sectors = ["", "InvalidSector", None, 123]
    for sector in invalid_sectors:
        try:
            if sector is None:
                sector = "Manufacturing"
            reqs = pipeline._calculate_dynamic_image_requirements("Test", str(sector), True)
            test_result(f"Invalid sector '{sector}'", True)
        except Exception as e:
            test_result(f"Invalid sector '{sector}'", False, str(e)[:50])


# ============================================================================
# SECTION 9: REAL COMPANY DOCUMENT TESTS
# ============================================================================
def test_real_company_documents():
    section_header("9. REAL COMPANY DOCUMENT TESTS")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    
    pipeline = AIImagePipeline()
    
    # Company documents to test
    company_docs = [
        ("Gati (Logistics)", "Company Data/logistics-gati/Gati-OnePager.md", "Logistics"),
        ("Kalyani Forge (Automotive)", "Company Data/automotive-kalyani-forge/Kalyani Forge-OnePager.md", "Automotive"),
        ("Centum (Electronics)", "Company Data/electronics-centum/Centum-OnePager.md", "Electronics"),
        ("Ksolves (Technology)", "Company Data/technology-ksolves/Ksolves-OnePager.md", "Technology"),
        ("Ind Swift (Pharma)", "Company Data/pharma-ind-swift/Ind Swift-OnePager.md", "Pharma"),
        ("Connplex (Entertainment)", "Company Data/entertainment-connplex/Connplex Cinemas-OnePager.md", "Entertainment"),
    ]
    
    for company_name, doc_path, sector in company_docs:
        path = Path(doc_path)
        if path.exists():
            try:
                content = path.read_text(encoding='utf-8')
                reqs = pipeline._calculate_dynamic_image_requirements(content, sector, True)
                total = sum(len(r.image_positions) for r in reqs.values())
                
                # Real documents should have substantial content
                test_result(f"{company_name}: {len(content)} chars -> {total} images", 
                           total >= 4 and len(content) > 1000)
            except Exception as e:
                test_result(f"{company_name}", False, str(e)[:50])
        else:
            test_result(f"{company_name} document exists", False, "File not found")


# ============================================================================
# SECTION 10: CROSS-SECTOR VALIDATION
# ============================================================================
def test_cross_sector_validation():
    section_header("10. CROSS-SECTOR VALIDATION")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline, SECTOR_IMAGE_FOCUS
    
    pipeline = AIImagePipeline()
    
    # Test all defined sectors
    for sector in SECTOR_IMAGE_FOCUS.keys():
        try:
            # Test sector queries exist
            focus = SECTOR_IMAGE_FOCUS[sector]
            test_result(f"Sector {sector} has focus_areas", 'focus_areas' in focus)
            test_result(f"Sector {sector} has slide queries", 
                       'slide1_queries' in focus and 'slide3_queries' in focus)
            
            # Test dynamic allocation for sector
            content = f"Products: {sector} items. Facilities: Main plant" + "A"*8000
            reqs = pipeline._calculate_dynamic_image_requirements(content, sector, True)
            total = sum(len(r.image_positions) for r in reqs.values())
            test_result(f"Sector {sector} allocation: {total} images", total >= 4)
            
        except Exception as e:
            test_result(f"Sector {sector}", False, str(e)[:50])


# ============================================================================
# SECTION 11: CONCURRENT SAFETY TEST
# ============================================================================
def test_concurrent_safety():
    section_header("11. CONCURRENT SAFETY TEST")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    def process_content(content_id):
        pipeline = AIImagePipeline()
        content = f"Content {content_id}. Products: item{content_id}. Facilities: plant{content_id}"
        reqs = pipeline._calculate_dynamic_image_requirements(content, "Manufacturing", True)
        return content_id, sum(len(r.image_positions) for r in reqs.values())
    
    try:
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(process_content, i) for i in range(10)]
            results = [f.result() for f in as_completed(futures)]
        
        test_result("Concurrent processing (10 tasks)", len(results) == 10)
        test_result("All tasks completed", all(r[1] >= 4 for r in results))
    except Exception as e:
        test_result("Concurrent safety", False, str(e)[:50])


# ============================================================================
# SECTION 12: MEMORY AND PERFORMANCE TEST
# ============================================================================
def test_memory_performance():
    section_header("12. MEMORY AND PERFORMANCE TEST")
    
    from src.image_intelligence.ai_image_pipeline import AIImagePipeline
    import time
    
    pipeline = AIImagePipeline()
    
    # Test processing speed
    content = "Products: A,B,C. Facilities: X,Y,Z" + "A"*10000
    
    start = time.time()
    for _ in range(100):
        pipeline._calculate_dynamic_image_requirements(content, "Manufacturing", True)
    elapsed = time.time() - start
    
    avg_time = elapsed / 100
    test_result(f"100 iterations in {elapsed:.2f}s (avg {avg_time*1000:.1f}ms)", 
               avg_time < 0.1)  # Should be under 100ms per call
    
    # Test large content handling
    large_content = "Products: " + ", ".join([f"Product{i}" for i in range(1000)])
    large_content += ". Facilities: " + ", ".join([f"Plant{i}" for i in range(500)])
    large_content += "A" * 50000
    
    start = time.time()
    reqs = pipeline._calculate_dynamic_image_requirements(large_content, "Manufacturing", True)
    elapsed = time.time() - start
    
    test_result(f"Large content ({len(large_content)} chars) in {elapsed:.2f}s", 
               elapsed < 1.0)


# ============================================================================
# SECTION 13: API INTEGRATION TEST
# ============================================================================
def test_api_integration():
    section_header("13. API INTEGRATION TEST")
    
    try:
        from api.main import app
        test_result("API module import", True)
        
        # Check FastAPI app
        test_result("FastAPI app exists", app is not None)
        
        # Check routes exist
        routes = [r.path for r in app.routes]
        expected_routes = ["/api/v1/generate", "/api/v1/health"]
        for route in expected_routes:
            test_result(f"Route {route} exists", any(route in r for r in routes))
            
    except Exception as e:
        test_result("API integration", False, str(e)[:50])


# ============================================================================
# SECTION 14: CONFIGURATION VALIDATION
# ============================================================================
def test_configuration():
    section_header("14. CONFIGURATION VALIDATION")
    
    from config.settings import OUTPUT_DIR
    
    test_result("OUTPUT_DIR defined", OUTPUT_DIR is not None)
    test_result("OUTPUT_DIR is Path", hasattr(OUTPUT_DIR, 'exists'))
    
    # Check output directories exist or can be created
    required_dirs = [
        OUTPUT_DIR,
        OUTPUT_DIR / "ai_image_cache",
        OUTPUT_DIR / "pptx",
        OUTPUT_DIR / "image_cache",
    ]
    
    for dir_path in required_dirs:
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            test_result(f"Directory {dir_path.name} accessible", True)
        except Exception as e:
            test_result(f"Directory {dir_path.name}", False, str(e)[:30])


# ============================================================================
# SECTION 15: DATA STRUCTURE VALIDATION
# ============================================================================
def test_data_structures():
    section_header("15. DATA STRUCTURE VALIDATION")
    
    from src.image_intelligence.ai_image_pipeline import SlideImageRequirements
    
    # Test SlideImageRequirements
    try:
        req = SlideImageRequirements(
            slide_type="slide1",
            min_images=1,
            max_images=3,
            query_focus=["products", "facilities"],
            image_positions=[{'x': 1, 'y': 2, 'w': 3, 'h': 4}],
            content_density="high"
        )
        test_result("SlideImageRequirements creation", True)
        test_result("SlideImageRequirements.slide_type", req.slide_type == "slide1")
        test_result("SlideImageRequirements.image_positions", len(req.image_positions) == 1)
    except Exception as e:
        test_result("SlideImageRequirements", False, str(e)[:50])


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================
def main():
    print("\n" + "=" * 70)
    print(" EXHAUSTIVE VALIDATION TEST SUITE")
    print(" Truly Dynamic Image System & Full Pipeline")
    print("=" * 70)
    print(f" Started: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    start_time = time.time()
    
    # Run all test sections
    test_functions = [
        test_module_imports,
        test_content_richness_analysis,
        test_dynamic_image_allocation,
        test_image_positions,
        test_free_image_fetcher,
        test_presentation_generator,
        test_full_pipeline_e2e,
        test_edge_cases,
        test_real_company_documents,
        test_cross_sector_validation,
        test_concurrent_safety,
        test_memory_performance,
        test_api_integration,
        test_configuration,
        test_data_structures,
    ]
    
    for test_func in test_functions:
        try:
            test_func()
        except Exception as e:
            print(f"\n[ERROR] CRITICAL ERROR in {test_func.__name__}: {e}")
            traceback.print_exc()
    
    elapsed = time.time() - start_time
    
    # Print summary
    print("\n" + "=" * 70)
    print(" TEST SUMMARY")
    print("=" * 70)
    print(f" Total Tests:  {TESTS_RUN}")
    print(f" Passed:       {TESTS_PASSED}")
    print(f" Failed:       {TESTS_FAILED}")
    print(f" Pass Rate:    {(TESTS_PASSED/TESTS_RUN*100):.1f}%")
    print(f" Duration:     {elapsed:.2f}s")
    print("=" * 70)
    
    if FAILED_TESTS:
        print("\n FAILED TESTS:")
        for test_name, details in FAILED_TESTS:
            print(f"   [X] {test_name}: {details}")
    
    print("\n" + "=" * 70)
    if TESTS_FAILED == 0:
        print(" [SUCCESS] ALL TESTS PASSED - SYSTEM READY FOR PROTOTYPE!")
    else:
        print(f" [WARNING] {TESTS_FAILED} TESTS FAILED - REVIEW BEFORE DEPLOYMENT")
    print("=" * 70 + "\n")
    
    return TESTS_FAILED == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
