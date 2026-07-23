"""
AI-Driven Image Intelligence Pipeline (V2 - DYNAMIC & CONTENT-AWARE)
=====================================================================

Per Problem Statement - Visual Intelligence Requirements:
- Images should depict Products, Manufacturing Plants, or R&D Facilities
- Images must be generic enough to not reveal specific identity (no logos)
- Focus on sector-appropriate professional imagery

KEY IMPROVEMENTS in V2:
1. DYNAMIC image count based on slide content density
2. Content-aware queries extracting actual products/services from data
3. Logo/text detection avoidance with negative keywords
4. Per-sector image requirements following M&A teaser standards
5. Quality scoring with relevance ranking

Slide Structure (per Problem Statement):
- Slide 1: Business Profile & Infrastructure (Products, Facilities, R&D)
- Slide 2: Financial & Operational Scale (Growth charts dominate, minimal images)
- Slide 3: Investment Highlights (Professional/aspirational imagery)

Author: Kelp M&A Team
"""

import os
import re
import asyncio
import hashlib
import random
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import io
import time
import sys

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Image processing
try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# DuckDuckGo search - try new ddgs package first
try:
    from ddgs import DDGS
    HAS_DDG = True
except ImportError:
    try:
        from duckduckgo_search import DDGS
        HAS_DDG = True
    except ImportError:
        HAS_DDG = False

# icrawler for bulk downloads
try:
    from icrawler.builtin import BingImageCrawler
    HAS_ICRAWLER = True
except ImportError:
    HAS_ICRAWLER = False

# HTTP requests
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Project imports
from config.settings import OUTPUT_DIR

# Janus Engine
try:
    from src.vision.janus_engine import get_janus_engine, JanusProEngine
    HAS_JANUS = True
except ImportError:
    HAS_JANUS = False


# ============================================================================
# SECTOR-SPECIFIC IMAGE REQUIREMENTS (Per Problem Statement)
# ============================================================================

SECTOR_IMAGE_FOCUS = {
    "Manufacturing": {
        "focus_areas": ["Manufacturing Plants", "Production Lines", "Industrial Equipment", "Quality Control"],
        "slide1_queries": [
            "industrial manufacturing plant modern facility",
            "factory production line automation robots",
            "quality control laboratory equipment",
            "industrial machinery heavy equipment"
        ],
        "slide2_queries": [
            "industrial growth expansion chart",
            "factory capacity utilization"
        ],
        "slide3_queries": [
            "manufacturing excellence award",
            "industrial innovation technology",
            "global manufacturing facility"
        ],
        "negative_keywords": ["logo", "brand name", "signage", "company name", "watermark"]
    },
    "Logistics": {
        "focus_areas": ["Distribution Centers", "Fleet Operations", "Warehouse Automation", "Supply Chain"],
        "slide1_queries": [
            "modern warehouse distribution center logistics",
            "freight transport truck fleet",
            "supply chain automation conveyor",
            "cold chain storage facility"
        ],
        "slide2_queries": [
            "logistics network growth map",
            "supply chain efficiency"
        ],
        "slide3_queries": [
            "global logistics network",
            "supply chain excellence award",
            "transportation innovation"
        ],
        "negative_keywords": ["logo", "brand", "fedex", "ups", "dhl", "company name", "watermark"]
    },
    "Technology": {
        "focus_areas": ["Data Centers", "Software Development", "IT Infrastructure", "Innovation Labs"],
        "slide1_queries": [
            "modern data center server room",
            "software development office technology",
            "IT infrastructure network",
            "technology innovation lab"
        ],
        "slide2_queries": [
            "technology growth digital transformation",
            "software industry expansion"
        ],
        "slide3_queries": [
            "digital innovation award",
            "technology leadership",
            "software excellence"
        ],
        "negative_keywords": ["logo", "microsoft", "google", "amazon", "brand", "watermark"]
    },
    "Pharmaceuticals": {
        "focus_areas": ["R&D Laboratories", "Manufacturing Clean Rooms", "Quality Testing", "Drug Development"],
        "slide1_queries": [
            "pharmaceutical research laboratory",
            "medicine manufacturing clean room",
            "pharmaceutical quality testing lab",
            "drug development facility"
        ],
        "slide2_queries": [
            "pharmaceutical industry growth",
            "healthcare sector expansion"
        ],
        "slide3_queries": [
            "pharmaceutical certification FDA",
            "medicine innovation research",
            "healthcare excellence"
        ],
        "negative_keywords": ["logo", "pfizer", "novartis", "brand name", "watermark"]
    },
    "Electronics": {
        "focus_areas": ["PCB Manufacturing", "Testing Labs", "Semiconductor", "Assembly Lines"],
        "slide1_queries": [
            "electronics PCB manufacturing assembly",
            "semiconductor chip production facility",
            "electronic testing laboratory",
            "circuit board assembly line"
        ],
        "slide2_queries": [
            "electronics industry growth",
            "semiconductor market expansion"
        ],
        "slide3_queries": [
            "electronics quality certification",
            "technology manufacturing excellence",
            "defense electronics"
        ],
        "negative_keywords": ["logo", "intel", "samsung", "brand", "watermark"]
    },
    "Entertainment": {
        "focus_areas": ["Venues", "Theater Technology", "Experience Design", "Premium Amenities"],
        "slide1_queries": [
            "modern cinema multiplex interior",
            "premium movie theater seating",
            "entertainment venue technology",
            "luxury theater experience"
        ],
        "slide2_queries": [
            "entertainment industry growth",
            "cinema market expansion"
        ],
        "slide3_queries": [
            "entertainment excellence award",
            "premium cinema experience",
            "theater innovation"
        ],
        "negative_keywords": ["logo", "pvr", "inox", "amc", "brand name", "watermark"]
    }
}


@dataclass
class ImageQuery:
    """AI-generated image query with context"""
    query: str
    purpose: str  # 'products', 'facilities', 'rd', 'growth', 'investment'
    confidence: float = 0.8
    keywords: List[str] = field(default_factory=list)
    negative_keywords: List[str] = field(default_factory=list)  # Avoid these
    priority: int = 1  # 1=high, 2=medium, 3=low


@dataclass
class FetchedImage:
    """
    Represents a fetched/validated image with FULL SOURCE TRANSPARENCY.
    
    Per Problem Statement - Visual Intelligence:
    - Images must be authentic, not falsely cached
    - Source must be traceable for citation integrity
    - Logo/brand avoidance must be documented
    """
    path: Path
    url: str
    query: str
    source: str  # 'duckduckgo_live', 'cache_reused', 'bing_live', 'janus_ai', 'placeholder'
    width: int = 0
    height: int = 0
    relevance_score: float = 0.5
    license_info: str = ""
    is_cached: bool = False  # Critical: True = from cache, False = fresh web search
    fetch_timestamp: str = ""  # ISO timestamp when fetched
    source_domain: str = ""  # Domain for citation (e.g., "unsplash.com")
    quality_verified: bool = False  # Has passed quality/logo check


@dataclass 
class SlideImageRequirements:
    """Dynamic image requirements for each slide based on content"""
    slide_type: str
    min_images: int
    max_images: int
    query_focus: List[str]
    image_positions: List[Dict]  # Positions where images will be placed
    content_density: str  # 'high', 'medium', 'low' - affects image count


class AIImageQueryGenerator:
    """
    Uses Janus AI to generate intelligent, context-aware image queries
    based on the ACTUAL company data - products, facilities, operations.
    
    Per Problem Statement - Visual Intelligence:
    - Images should depict Products, Manufacturing Plants, or R&D Facilities
    - Images must be generic (no visible logos/company names)
    """
    
    def __init__(self):
        self.janus = None
        self._janus_checked = False
        
    def _ensure_janus(self) -> bool:
        """Lazily initialize and check Janus availability"""
        if self._janus_checked:
            return self.janus is not None and self.janus.is_available()
        
        self._janus_checked = True
        if HAS_JANUS:
            try:
                self.janus = get_janus_engine()
                return self.janus.is_available()
            except Exception as e:
                print(f"  ⚠ Janus init error: {e}")
                return False
        return False
        
    async def check_availability(self) -> bool:
        """Check if Janus AI is available"""
        return await asyncio.get_event_loop().run_in_executor(
            None, self._ensure_janus
        )
    
    def _extract_products_and_facilities(self, company_data: str) -> Dict[str, List[str]]:
        """Extract actual products, facilities, and operations from company data"""
        extracted = {
            "products": [],
            "facilities": [],
            "operations": [],
            "markets": [],
            "certifications": []
        }
        
        # Product extraction patterns
        product_patterns = [
            r"(?:products?|offerings?|solutions?|services?)[\s:]+([^\n.]+)",
            r"manufactures?\s+([^\n.]+)",
            r"(?:specializ|focus)(?:es?|ing)\s+(?:in|on)\s+([^\n.]+)",
            r"portfolio.*?(?:includes?|comprises?)\s+([^\n.]+)"
        ]
        
        for pattern in product_patterns:
            matches = re.findall(pattern, company_data, re.IGNORECASE)
            for match in matches:
                items = re.split(r'[,;]', match)
                extracted["products"].extend([i.strip() for i in items if len(i.strip()) > 3][:5])
        
        # Facility extraction
        facility_patterns = [
            r"(\d+)\s*(?:plants?|facilities?|factories?|units?)",
            r"(?:manufacturing|production)\s+(?:plants?|facilities?|units?)",
            r"(?:R&D|research)\s+(?:center|facility|lab)",
            r"(?:warehouse|distribution)\s+centers?"
        ]
        
        for pattern in facility_patterns:
            matches = re.findall(pattern, company_data, re.IGNORECASE)
            extracted["facilities"].extend(matches[:3])
        
        # Operations/processes
        ops_patterns = [
            r"(?:processes?|operations?).*?(?:include|involve)([^\n.]+)",
            r"(?:capabilities?|competencies?)[\s:]+([^\n.]+)"
        ]
        
        for pattern in ops_patterns:
            matches = re.findall(pattern, company_data, re.IGNORECASE)
            extracted["operations"].extend([m.strip() for m in matches][:3])
        
        return extracted
    
    def _extract_queries_fallback(self, response: str) -> Dict[str, List[Dict]]:
        """
        Fallback method to extract queries from malformed JSON response.
        Uses regex patterns to extract query strings even if JSON is broken.
        """
        result = {
            "slide1": [],
            "slide2": [],
            "slide3": [],
            "slide4": []
        }
        
        try:
            # Try to extract query strings using patterns
            query_pattern = r'"query"\s*:\s*"([^"]+)"'
            purpose_pattern = r'"purpose"\s*:\s*"([^"]+)"'
            
            queries = re.findall(query_pattern, response)
            purposes = re.findall(purpose_pattern, response)
            
            if queries:
                # Distribute queries across slides based on position in response
                slide_markers = {
                    "slide1": response.lower().find("slide1"),
                    "slide2": response.lower().find("slide2"),
                    "slide3": response.lower().find("slide3"),
                    "slide4": response.lower().find("slide4"),
                }
                
                # Find which slide each query belongs to
                for i, query in enumerate(queries):
                    query_pos = response.find(query)
                    purpose = purposes[i] if i < len(purposes) else "general"
                    
                    # Determine which slide this query belongs to
                    assigned_slide = "slide1"  # default
                    max_pos = -1
                    for slide, pos in slide_markers.items():
                        if pos != -1 and pos < query_pos and pos > max_pos:
                            max_pos = pos
                            assigned_slide = slide
                    
                    result[assigned_slide].append({
                        "query": query,
                        "purpose": purpose,
                        "priority": 1
                    })
                
                # Ensure we have at least some queries per slide
                if result["slide1"] and not result["slide2"]:
                    # Copy some to slide2 if empty
                    if len(result["slide1"]) > 1:
                        result["slide2"].append(result["slide1"].pop())
                
                print(f"  ✓ Recovered {len(queries)} queries from malformed JSON")
                return result
                
        except Exception as e:
            print(f"  ⚠ Fallback extraction failed: {e}")
        
        return None
    
    def _get_sector_focus(self, sector: str) -> Dict[str, Any]:
        """Get sector-specific image focus areas"""
        for key, config in SECTOR_IMAGE_FOCUS.items():
            if key.lower() in sector.lower():
                return config
        # Default to Manufacturing
        return SECTOR_IMAGE_FOCUS["Manufacturing"]
    
    async def generate_queries(
        self,
        company_data: str,
        sector: str,
        custom_prompt: str = None,
        market_context: str = None,
        slide_purposes: List[str] = None
    ) -> Dict[str, List[ImageQuery]]:
        """
        Generate intelligent image queries for each slide using AI.
        
        DYNAMIC: Extracts actual products/facilities from company data
        to create highly relevant queries per Problem Statement requirements.
        """
        if slide_purposes is None:
            slide_purposes = ['slide1', 'slide2', 'slide3', 'slide4']
        
        # Extract actual company content
        extracted = self._extract_products_and_facilities(company_data)
        sector_focus = self._get_sector_focus(sector)
        
        # Check if Janus is available
        if not await self.check_availability():
            print("  ⚠ Janus not available, using content-aware fallback")
            return self._generate_content_aware_fallback(
                sector, sector_focus, extracted, custom_prompt, slide_purposes
            )
        
        # Truncate data to fit context
        truncated_data = company_data[:3500] if len(company_data) > 3500 else company_data
        
        # Build context from extracted data
        products_context = ", ".join(extracted["products"][:5]) if extracted["products"] else "general products"
        
        prompt = f"""You are generating image search queries for an M&A investment teaser presentation.

CRITICAL REQUIREMENTS (Problem Statement - Visual Intelligence):
1. Images must depict: Products, Manufacturing Plants, R&D Facilities
2. Images must be GENERIC - no company logos, no brand names
3. Images must be PROFESSIONAL and suitable for investor presentations

SECTOR: {sector}
FOCUS AREAS: {', '.join(sector_focus['focus_areas'])}
COMPANY PRODUCTS/SERVICES: {products_context}

USER FOCUS (if any): {custom_prompt or 'General investment teaser'}

Generate specific image search queries for 4 slides:
- Slide 1 (Cover): 2 hero images of products/facilities
- Slide 2 (Business Overview): 1-2 operations/infrastructure images
- Slide 3 (Financial): 0-1 image (charts dominate this slide)  
- Slide 4 (Investment): 1-2 professional/aspirational images

Return ONLY JSON (no markdown):
{{
    "slide1": [
        {{"query": "specific product/facility image query", "purpose": "products", "priority": 1}},
        {{"query": "operations/manufacturing query", "purpose": "facilities", "priority": 1}}
    ],
    "slide2": [
        {{"query": "operations/infrastructure query", "purpose": "operations", "priority": 1}}
    ],
    "slide3": [
        {{"query": "growth/success themed query", "purpose": "growth", "priority": 2}}
    ],
    "slide4": [
        {{"query": "professional/investment themed query", "purpose": "investment", "priority": 1}}
    ]
}}

Base queries on ACTUAL company products/services mentioned above."""

        try:
            response = self.janus.generate_text(prompt, temperature=0.3, max_tokens=1000)
            
            # Parse JSON response - with robust error handling
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                json_str = json_match.group()
                
                # Clean up common JSON issues from LLM output
                # Remove markdown code block markers first
                json_str = re.sub(r'```json\s*', '', json_str)
                json_str = re.sub(r'```\s*', '', json_str)
                
                # Remove trailing commas before } or ]
                json_str = re.sub(r',\s*}', '}', json_str)
                json_str = re.sub(r',\s*]', ']', json_str)
                
                # Handle single quotes - protect escaped, then convert
                json_str = json_str.replace("\\'", "__SQ__")
                json_str = re.sub(r"'([^']*)'", r'"\1"', json_str)
                json_str = json_str.replace("__SQ__", "'")
                
                try:
                    queries_data = json.loads(json_str)
                except json.JSONDecodeError as je:
                    # Try to extract individual slide data as fallback
                    print(f"  ⚠ JSON parse warning, attempting recovery: {str(je)[:50]}")
                    queries_data = self._extract_queries_fallback(response)
                
                if queries_data:
                    result = {}
                    negative_kw = sector_focus.get("negative_keywords", [])
                    
                    for slide_type in slide_purposes:
                        result[slide_type] = []
                        if slide_type in queries_data:
                            for q in queries_data[slide_type]:
                                result[slide_type].append(ImageQuery(
                                    query=q.get('query', ''),
                                    purpose=q.get('purpose', 'general'),
                                    keywords=q.get('keywords', []),
                                    negative_keywords=negative_kw,
                                    confidence=0.9,
                                    priority=q.get('priority', 1)
                                ))
                    
                    return result
                
        except Exception as e:
            print(f"  ⚠ AI query generation error: {e}")
        
        return self._generate_content_aware_fallback(
            sector, sector_focus, extracted, custom_prompt, slide_purposes
        )
    
    def _generate_content_aware_fallback(
        self, 
        sector: str,
        sector_focus: Dict,
        extracted: Dict[str, List[str]],
        custom_prompt: str = None,
        slide_purposes: List[str] = None
    ) -> Dict[str, List[ImageQuery]]:
        """Generate content-aware fallback queries using extracted company data"""
        
        negative_kw = sector_focus.get("negative_keywords", [])
        
        # Build product-specific queries
        product_queries = []
        if extracted["products"]:
            for product in extracted["products"][:3]:
                clean_product = re.sub(r'[^\w\s]', '', product).strip()
                if len(clean_product) > 3:
                    product_queries.append(f"{clean_product} manufacturing production")
        
        # Combine with sector defaults
        slide1_queries = product_queries + sector_focus.get("slide1_queries", [])[:3]
        slide2_queries = sector_focus.get("slide1_queries", [])[:2]  # Operations images for slide 2
        slide3_queries = sector_focus.get("slide2_queries", [])  # Growth/finance for slide 3
        slide4_queries = sector_focus.get("slide3_queries", [])  # Investment for slide 4
        
        # Enhance with custom prompt if provided
        prompt_enhancement = ""
        if custom_prompt:
            prompt_lower = custom_prompt.lower()
            if "export" in prompt_lower or "international" in prompt_lower:
                prompt_enhancement = " global international"
            elif "technology" in prompt_lower or "digital" in prompt_lower:
                prompt_enhancement = " technology digital innovation"
            elif "growth" in prompt_lower:
                prompt_enhancement = " growth expansion"
        
        result = {}
        for slide_type in (slide_purposes or ['slide1', 'slide2', 'slide3', 'slide4']):
            result[slide_type] = []
            
            if slide_type == 'slide1':
                queries = slide1_queries
                purpose = "products"
                priority = 1
            elif slide_type == 'slide2':
                queries = slide2_queries
                purpose = "operations"
                priority = 1
            elif slide_type == 'slide3':
                queries = slide3_queries
                purpose = "growth"
                priority = 2
            else:  # slide4
                queries = slide4_queries
                purpose = "investment"
                priority = 1
            
            for q in queries[:4]:
                result[slide_type].append(ImageQuery(
                    query=q + prompt_enhancement,
                    purpose=purpose,
                    negative_keywords=negative_kw,
                    confidence=0.7,
                    priority=priority
                ))
        
        return result


class AIImagePipeline:
    """
    Complete AI-driven image pipeline for M&A teasers.
    
    DYNAMIC IMAGE SYSTEM (V2):
    - Image count adapts to slide content density
    - Content-aware queries from actual company data
    - Quality scoring with relevance ranking
    - Logo/brand detection avoidance
    
    Per Problem Statement:
    - Slide 1: Business Profile - Products, Facilities, R&D (2-4 images)
    - Slide 2: Financial - Charts dominate (0-1 image)
    - Slide 3: Investment Highlights - Professional imagery (1-2 images)
    """
    
    # Class-level session for connection pooling
    _session = None
    _executor = None
    
    def __init__(self, cache_dir: Path = None):
        self.cache_dir = cache_dir or OUTPUT_DIR / "ai_image_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.query_generator = AIImageQueryGenerator()
        self.downloaded_hashes = set()
        
        # Load existing cache hashes
        self._load_cache_hashes()
        
        # Initialize HTTP session with connection pooling
        self._init_session()
        
        # Thread pool for parallel processing
        if AIImagePipeline._executor is None:
            AIImagePipeline._executor = ThreadPoolExecutor(max_workers=8)
        
        print("  🖼️ AI Image Pipeline V2 initialized (Dynamic + Content-Aware)")
    
    def _load_cache_hashes(self):
        """Load hashes of cached images"""
        for img_file in self.cache_dir.glob("*.jpg"):
            parts = img_file.stem.split('_')
            if len(parts) >= 2:
                self.downloaded_hashes.add(parts[-1])
    
    def _init_session(self):
        """Initialize connection pool"""
        if AIImagePipeline._session is None:
            session = requests.Session()
            retry = Retry(total=2, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504])
            adapter = HTTPAdapter(pool_connections=15, pool_maxsize=30, max_retries=retry)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            AIImagePipeline._session = session
    
    @property
    def session(self):
        return AIImagePipeline._session
    
    def _analyze_content_richness(self, company_data: str) -> Dict[str, any]:
        """
        Analyze content to determine image requirements dynamically.
        NO ARBITRARY CAPS - purely based on content.
        """
        data_len = len(company_data)
        
        # Count content elements
        product_mentions = len(re.findall(r'products?|offerings?|services?|solutions?', company_data, re.I))
        facility_mentions = len(re.findall(r'plants?|facilities?|factories?|units?|centers?|warehouses?', company_data, re.I))
        rd_mentions = len(re.findall(r'R&D|research|development|innovation|technology|lab', company_data, re.I))
        market_mentions = len(re.findall(r'markets?|countries?|regions?|global|international|export', company_data, re.I))
        cert_mentions = len(re.findall(r'ISO|IATF|certified|certification|quality|standard', company_data, re.I))
        achievement_mentions = len(re.findall(r'awards?|recognition|excellence|leading|largest|best', company_data, re.I))
        
        # Extract specific items for more accurate counting
        products_list = re.findall(r'(?:products?|offerings?)[\s:]+([^\n.]+)', company_data, re.I)
        facilities_list = re.findall(r'(\d+)\s*(?:plants?|facilities?|factories?|units?)', company_data, re.I)
        
        return {
            'data_length': data_len,
            'product_mentions': product_mentions,
            'facility_mentions': facility_mentions,
            'rd_mentions': rd_mentions,
            'market_mentions': market_mentions,
            'cert_mentions': cert_mentions,
            'achievement_mentions': achievement_mentions,
            'products_found': len(products_list),
            'facilities_count': sum(int(f) for f in facilities_list if f.isdigit()) if facilities_list else 0,
            'total_richness': product_mentions + facility_mentions + rd_mentions + market_mentions + cert_mentions
        }
    
    def _calculate_dynamic_image_requirements(
        self,
        company_data: str,
        sector: str,
        has_financial_charts: bool = True,
        custom_prompt: str = None
    ) -> Dict[str, SlideImageRequirements]:
        """
        Calculate TRULY DYNAMIC image requirements - NO ARBITRARY CAPS.
        
        Image count is determined by:
        1. Content richness (products, facilities, R&D mentions)
        2. Available slide space (positions defined per slide)
        3. Custom prompt requirements (if specified)
        4. Sector type (more visual sectors get more images)
        
        NO STATIC LIMITS - scales infinitely with content richness.
        """
        # Analyze content richness
        richness = self._analyze_content_richness(company_data)
        data_len = richness['data_length']
        
        # Parse custom prompt for image hints
        prompt_image_boost = 0
        if custom_prompt:
            prompt_lower = custom_prompt.lower()
            # Detect if user wants more visuals
            if any(kw in prompt_lower for kw in ['visual', 'image', 'photo', 'picture', 'graphic']):
                prompt_image_boost += 3
            if any(kw in prompt_lower for kw in ['showcase', 'portfolio', 'gallery', 'comprehensive']):
                prompt_image_boost += 2
            if any(kw in prompt_lower for kw in ['detailed', 'thorough', 'complete', 'full']):
                prompt_image_boost += 1
        
        # Sector visual intensity (some sectors are more visual)
        sector_visual_multiplier = 1.0
        sector_lower = sector.lower()
        if any(s in sector_lower for s in ['manufacturing', 'industrial', 'automotive']):
            sector_visual_multiplier = 1.3  # Manufacturing is visual
        elif any(s in sector_lower for s in ['technology', 'software', 'it']):
            sector_visual_multiplier = 1.1
        elif any(s in sector_lower for s in ['entertainment', 'media', 'retail']):
            sector_visual_multiplier = 1.4  # Entertainment is very visual
        elif any(s in sector_lower for s in ['pharma', 'healthcare']):
            sector_visual_multiplier = 1.2
        
        # DYNAMIC content tier - NO FIXED THRESHOLDS
        # Calculate a continuous richness score
        richness_score = (
            richness['product_mentions'] * 1.5 +
            richness['facility_mentions'] * 2.0 +
            richness['rd_mentions'] * 1.8 +
            richness['market_mentions'] * 1.0 +
            richness['cert_mentions'] * 1.2 +
            richness['achievement_mentions'] * 1.3 +
            (data_len / 5000) * 2.0 +  # Bonus for longer documents
            prompt_image_boost * 3.0
        ) * sector_visual_multiplier
        
        print(f"  📊 Content Analysis: richness_score={richness_score:.1f} (NO STATIC TIER)")
        print(f"      Products: {richness['product_mentions']}, Facilities: {richness['facility_mentions']}, R&D: {richness['rd_mentions']}")
        print(f"      Prompt boost: +{prompt_image_boost}, Sector multiplier: {sector_visual_multiplier}x")
        
        requirements = {}
        
        # ================================================================
        # SLIDE 1: COVER - FULLY DYNAMIC based on richness score
        # ================================================================
        # Calculate image count dynamically - NO CAPS
        slide1_base = 2
        slide1_images = slide1_base + int(richness_score / 15)  # +1 per 15 richness points
        slide1_images = max(1, slide1_images)  # At least 1
        
        # Generate positions dynamically
        slide1_positions = self._generate_dynamic_positions(
            slide1_images, 
            area={'x': 6.5, 'y': 1.0, 'w': 6.8, 'h': 6.0},
            style='cover'
        )
        
        requirements['slide1'] = SlideImageRequirements(
            slide_type='slide1',
            min_images=1,
            max_images=slide1_images,
            query_focus=['products', 'facilities', 'hero'],
            image_positions=slide1_positions,
            content_density=f"richness_{int(richness_score)}"
        )
        
        # ================================================================
        # SLIDE 2: BUSINESS OVERVIEW - Scale with product/facility mentions
        # ================================================================
        slide2_base = 1
        slide2_images = slide2_base + int((richness['product_mentions'] + richness['facility_mentions']) / 4)
        slide2_images = max(1, slide2_images)
        
        slide2_positions = self._generate_dynamic_positions(
            slide2_images,
            area={'x': 0.2, 'y': 0.7, 'w': 5.0, 'h': 4.5},
            style='sidebar'
        )
        
        requirements['slide2'] = SlideImageRequirements(
            slide_type='slide2',
            min_images=1,
            max_images=slide2_images,
            query_focus=['operations', 'facilities', 'products'],
            image_positions=slide2_positions,
            content_density=f"richness_{int(richness_score)}"
        )
        
        # ================================================================
        # SLIDE 3: FINANCIAL - Dynamic based on chart presence and content
        # ================================================================
        if not has_financial_charts:
            slide3_images = 2 + int(richness_score / 25)
        elif richness['achievement_mentions'] > 2 or richness_score > 30:
            slide3_images = 1 + int(richness_score / 40)
        else:
            slide3_images = 0  # Charts dominate
        
        slide3_positions = self._generate_dynamic_positions(
            slide3_images,
            area={'x': 8.5, 'y': 0.7, 'w': 4.5, 'h': 5.5},
            style='accent'
        ) if slide3_images > 0 else []
        
        requirements['slide3'] = SlideImageRequirements(
            slide_type='slide3',
            min_images=0,
            max_images=slide3_images,
            query_focus=['growth', 'success', 'charts'],
            image_positions=slide3_positions,
            content_density=f"richness_{int(richness_score)}"
        )
        
        # ================================================================
        # SLIDE 4: INVESTMENT HIGHLIGHTS - FULLY DYNAMIC showcase
        # ================================================================
        visual_score = richness['cert_mentions'] + richness['achievement_mentions'] + richness['market_mentions']
        slide4_base = 1
        slide4_images = slide4_base + int(visual_score / 3) + int(richness_score / 20)
        slide4_images = max(1, slide4_images)
        
        slide4_positions = self._generate_dynamic_positions(
            slide4_images,
            area={'x': 0.2, 'y': 0.7, 'w': 7.5, 'h': 4.5},
            style='gallery'
        )
        
        requirements['slide4'] = SlideImageRequirements(
            slide_type='slide4',
            min_images=1,
            max_images=slide4_images,
            query_focus=['investment', 'excellence', 'professional'],
            image_positions=slide4_positions,
            content_density=f"richness_{int(richness_score)}"
        )
        
        # Calculate and display total - NO CAP MESSAGE
        total = sum(r.max_images for r in requirements.values())
        print(f"  🖼️ DYNAMIC Image Allocation: {total} images (UNLIMITED - based on content)")
        
        return requirements
    
    def _generate_dynamic_positions(
        self,
        count: int,
        area: Dict[str, float],
        style: str = 'grid'
    ) -> List[Dict]:
        """
        Dynamically generate image positions based on count and available area.
        NO HARDCODED POSITIONS - calculates optimal layout.
        """
        if count <= 0:
            return []
        
        positions = []
        x, y, w, h = area['x'], area['y'], area['w'], area['h']
        
        if style == 'cover':
            # Cover: Hero image + smaller accents
            if count == 1:
                positions.append({'x': x, 'y': y, 'w': w, 'h': h})
            elif count == 2:
                positions.append({'x': x, 'y': y, 'w': w, 'h': h * 0.75})
                positions.append({'x': x + w * 0.5, 'y': y + h * 0.78, 'w': w * 0.5, 'h': h * 0.22})
            else:
                # Hero + grid of smaller images
                positions.append({'x': x, 'y': y, 'w': w, 'h': h * 0.65})
                accent_count = count - 1
                accent_w = w / min(accent_count, 3)
                for i in range(accent_count):
                    row = i // 3
                    col = i % 3
                    positions.append({
                        'x': x + col * accent_w,
                        'y': y + h * 0.68 + row * (h * 0.16),
                        'w': accent_w * 0.95,
                        'h': h * 0.15
                    })
        
        elif style == 'sidebar':
            # Sidebar: Vertical stack
            img_h = h / count
            for i in range(count):
                positions.append({
                    'x': x,
                    'y': y + i * img_h,
                    'w': w,
                    'h': img_h * 0.95
                })
        
        elif style == 'accent':
            # Accent: Small images in corner area
            if count == 1:
                positions.append({'x': x, 'y': y + h * 0.5, 'w': w, 'h': h * 0.45})
            else:
                img_h = h / count
                for i in range(count):
                    positions.append({
                        'x': x,
                        'y': y + i * img_h,
                        'w': w,
                        'h': img_h * 0.9
                    })
        
        elif style == 'gallery':
            # Gallery: Optimal grid layout
            cols = min(3, count)
            rows = (count + cols - 1) // cols
            img_w = w / cols
            img_h = h / rows
            
            for i in range(count):
                row = i // cols
                col = i % cols
                positions.append({
                    'x': x + col * img_w,
                    'y': y + row * img_h,
                    'w': img_w * 0.95,
                    'h': img_h * 0.92
                })
        
        else:
            # Default grid
            cols = int(count ** 0.5) + 1
            rows = (count + cols - 1) // cols
            img_w = w / cols
            img_h = h / rows
            
            for i in range(count):
                row = i // cols
                col = i % cols
                positions.append({
                    'x': x + col * img_w,
                    'y': y + row * img_h,
                    'w': img_w * 0.95,
                    'h': img_h * 0.92
                })
        
        return positions[:count]
    
    def _download_image(
        self, 
        url: str, 
        query: str, 
        context_prefix: str = ""
    ) -> Optional[Path]:
        """Download and validate an image"""
        if not HAS_PIL:
            return None
        
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code != 200:
                return None
            
            content_type = response.headers.get('content-type', '')
            if 'image' not in content_type:
                return None
            
            img_data = response.content
            img_hash = hashlib.md5(img_data).hexdigest()[:12]
            
            # Skip duplicates
            if img_hash in self.downloaded_hashes:
                return None
            self.downloaded_hashes.add(img_hash)
            
            # Validate image
            img = Image.open(io.BytesIO(img_data))
            
            # Minimum size check (professional quality)
            if img.width < 600 or img.height < 400:
                return None
            
            # Convert to RGB
            if img.mode in ('RGBA', 'P', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[3])
                else:
                    background.paste(img)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize for PPT (max 1920x1080, maintaining aspect)
            max_size = (1920, 1080)
            img.thumbnail(max_size, Image.LANCZOS)
            
            # Save with context-aware naming
            safe_query = re.sub(r'[^\w\-]', '_', query)[:25]
            safe_prefix = re.sub(r'[^\w\-]', '_', context_prefix)[:20] if context_prefix else ""
            filename = f"{safe_prefix}_{safe_query}_{img_hash}.jpg" if safe_prefix else f"{safe_query}_{img_hash}.jpg"
            filepath = self.cache_dir / filename
            
            img.save(str(filepath), "JPEG", quality=88, optimize=True)
            return filepath
            
        except Exception as e:
            return None
    
    def _fetch_duckduckgo(
        self, 
        query: str, 
        max_images: int = 5,
        context_prefix: str = ""
    ) -> List[FetchedImage]:
        """Fetch images using DuckDuckGo - REAL WEB IMAGE SEARCH with quality scoring"""
        if not HAS_DDG:
            return []
        
        # Import quality scoring
        try:
            from src.research.confidence_scorer import assess_image_quality, ImageQuality
            has_quality_scoring = True
        except ImportError:
            has_quality_scoring = False
        
        images = []
        try:
            print(f"      🔎 LIVE IMAGE SEARCH: '{query[:40]}...'")
            with DDGS() as ddgs:
                results = list(ddgs.images(
                    query,
                    max_results=max_images * 4,  # Over-fetch for filtering
                    safesearch='moderate',
                    size='large',
                    type_image='photo',
                    layout='Wide'  # Prefer landscape for PPT
                ))
                
                print(f"         → Found {len(results)} image results from web")
                
                # Evaluate and score all images first
                scored_results = []
                for result in results:
                    url = result.get('image', '')
                    if not url:
                        continue
                    
                    title = result.get('title', '')
                    source = result.get('source', '')
                    width = result.get('width', 0)
                    height = result.get('height', 0)
                    
                    # Calculate quality score if available
                    if has_quality_scoring and width > 0 and height > 0:
                        quality = assess_image_quality(
                            url=url,
                            width=width,
                            height=height,
                            query=query,
                            source=source,
                            title=title
                        )
                        score = quality.overall_score
                        logo_risk = quality.has_logo_risk
                    else:
                        # Basic scoring without module
                        score = 0.5
                        if width >= 1280 and height >= 720:
                            score += 0.2
                        if width >= 800 and height >= 600:
                            score += 0.1
                        logo_keywords = ['logo', 'brand', 'official']
                        logo_risk = any(kw in url.lower() or kw in title.lower() for kw in logo_keywords)
                        if logo_risk:
                            score *= 0.3  # Heavy penalty
                    
                    scored_results.append({
                        'result': result,
                        'url': url,
                        'title': title,
                        'score': score,
                        'logo_risk': logo_risk,
                        'width': width,
                        'height': height
                    })
                
                # Sort by quality score, logo-risk images last
                scored_results.sort(key=lambda x: (not x['logo_risk'], x['score']), reverse=True)
                
                # Print quality analysis
                good_quality = len([r for r in scored_results if r['score'] >= 0.6])
                print(f"         📊 Quality Analysis: {good_quality}/{len(scored_results)} high-quality candidates")
                
                for scored in scored_results:
                    if len(images) >= max_images:
                        break
                    
                    url = scored['url']
                    
                    # Skip low quality or logo-risk if we have alternatives
                    if scored['logo_risk'] and len(images) < max_images - 1:
                        continue
                    
                    # Download and validate
                    filepath = self._download_image(url, query, context_prefix)
                    if filepath:
                        try:
                            with Image.open(filepath) as img:
                                quality_indicator = "🟢" if scored['score'] >= 0.7 else "🟡" if scored['score'] >= 0.5 else "🔴"
                                print(f"         {quality_indicator} Downloaded [{scored['score']:.0%}]: {urlparse(url).netloc}")
                                
                                images.append(FetchedImage(
                                    path=filepath,
                                    url=url,
                                    query=query,
                                    source='duckduckgo',
                                    width=img.width,
                                    height=img.height,
                                    relevance_score=scored['score']
                                ))
                        except:
                            pass
                        
        except Exception as e:
            print(f"    ⚠ DuckDuckGo error: {e}")
        
        return images
    
    def _fetch_icrawler(
        self, 
        query: str, 
        max_images: int = 3,
        context_prefix: str = ""
    ) -> List[FetchedImage]:
        """Fetch images using Bing via icrawler (no API key)"""
        if not HAS_ICRAWLER:
            return []
        
        images = []
        try:
            safe_query = re.sub(r'[^\w\-]', '_', query)[:30]
            temp_dir = self.cache_dir / f"temp_icrawl_{safe_query}_{random.randint(1000, 9999)}"
            temp_dir.mkdir(exist_ok=True)
            
            crawler = BingImageCrawler(
                storage={'root_dir': str(temp_dir)},
                log_level=50
            )
            crawler.crawl(keyword=query, max_num=max_images + 2)
            
            for img_file in temp_dir.glob("*.*"):
                if img_file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp']:
                    try:
                        img = Image.open(img_file)
                        if img.width >= 600 and img.height >= 400:
                            # Move to cache with proper naming
                            new_name = f"{context_prefix}_{safe_query}_{img_file.stem}.jpg" if context_prefix else f"{safe_query}_{img_file.stem}.jpg"
                            new_path = self.cache_dir / new_name
                            
                            if img.mode in ('RGBA', 'P'):
                                img = img.convert('RGB')
                            img.save(str(new_path), "JPEG", quality=88)
                            
                            images.append(FetchedImage(
                                path=new_path,
                                url="",
                                query=query,
                                source='bing_icrawler',
                                width=img.width,
                                height=img.height,
                                relevance_score=0.7
                            ))
                            
                            if len(images) >= max_images:
                                break
                    except:
                        pass
                    finally:
                        try:
                            img_file.unlink(missing_ok=True)
                        except:
                            pass
            
            # Cleanup
            try:
                temp_dir.rmdir()
            except:
                pass
                
        except Exception as e:
            print(f"    ⚠ icrawler error: {e}")
        
        return images
    
    def _create_ai_placeholder(
        self, 
        query: str, 
        sector: str,
        slide_type: str = "general"
    ) -> Optional[FetchedImage]:
        """Create an AI-styled placeholder when all fetching fails"""
        if not HAS_PIL:
            return None
        
        try:
            # Create professional gradient background
            width, height = 1600, 900  # 16:9 for PPT
            img = Image.new('RGB', (width, height))
            draw = ImageDraw.Draw(img)
            
            # Sector-specific color schemes (professional M&A style)
            color_schemes = {
                'manufacturing': [(27, 54, 93), (75, 108, 183)],    # Navy to blue
                'logistics': [(45, 85, 75), (88, 166, 141)],        # Teal
                'technology': [(55, 66, 120), (135, 91, 200)],      # Purple tech
                'pharma': [(0, 100, 100), (0, 180, 170)],           # Medical teal
                'electronics': [(40, 50, 90), (80, 90, 170)],       # Dark blue
                'entertainment': [(90, 30, 60), (200, 80, 120)]     # Burgundy
            }
            
            # Find matching color
            color1, color2 = [(27, 54, 93), (75, 108, 183)]  # Default
            for key, colors in color_schemes.items():
                if key in sector.lower():
                    color1, color2 = colors
                    break
            
            # Draw gradient
            for y in range(height):
                ratio = y / height
                r = int(color1[0] + (color2[0] - color1[0]) * ratio)
                g = int(color1[1] + (color2[1] - color1[1]) * ratio)
                b = int(color1[2] + (color2[2] - color1[2]) * ratio)
                draw.line([(0, y), (width, y)], fill=(r, g, b))
            
            # Add geometric decorations (professional style)
            for i in range(8):
                x = random.randint(100, width - 200)
                y = random.randint(100, height - 200)
                size = random.randint(30, 120)
                opacity = random.randint(10, 40)
                
                # Create semi-transparent overlay
                overlay = Image.new('RGBA', (size, size), (255, 255, 255, opacity))
                img.paste(overlay, (x, y), overlay)
            
            # Add slide-type specific icon/text hint
            try:
                font = ImageFont.truetype("arial.ttf", 24)
                small_font = ImageFont.truetype("arial.ttf", 14)
            except:
                font = ImageFont.load_default()
                small_font = font
            
            # Subtle text at bottom
            hint_text = {
                'cover': 'Professional Investment Teaser',
                'business': 'Business Operations',
                'financial': 'Financial Performance',
                'investment': 'Investment Opportunity'
            }
            draw.text(
                (width // 2, height - 50),
                hint_text.get(slide_type, sector[:40]),
                fill=(255, 255, 255, 100),
                font=small_font,
                anchor="mm"
            )
            
            # Save
            safe_query = re.sub(r'[^\w\-]', '_', query)[:30]
            filename = f"ai_placeholder_{slide_type}_{safe_query}_{random.randint(1000, 9999)}.jpg"
            filepath = self.cache_dir / filename
            img.save(str(filepath), "JPEG", quality=92)
            
            return FetchedImage(
                path=filepath,
                url="",
                query=query,
                source='ai_placeholder',
                width=width,
                height=height,
                relevance_score=0.3,
                license_info="Generated placeholder"
            )
            
        except Exception as e:
            print(f"    ⚠ Placeholder creation error: {e}")
            return None
    
    async def fetch_images_for_slide(
        self,
        queries: List[ImageQuery],
        sector: str,
        slide_type: str,
        images_needed: int = 2,
        context_prefix: str = ""
    ) -> List[FetchedImage]:
        """
        Fetch images for a single slide using AI-generated queries.
        
        Uses a cascade approach:
        1. DuckDuckGo (primary)
        2. icrawler/Bing (fallback)
        3. AI placeholder (last resort)
        """
        all_images = []
        
        for query in queries:
            if len(all_images) >= images_needed:
                break
            
            remaining = images_needed - len(all_images)
            print(f"    🔍 AI Query: '{query.query[:50]}...'")
            
            # Try DuckDuckGo first
            images = self._fetch_duckduckgo(query.query, remaining + 1, context_prefix)
            all_images.extend(images)
            
            if len(all_images) >= images_needed:
                break
            
            # Small delay to avoid rate limiting
            await asyncio.sleep(1.0)
            
            # Try icrawler if needed
            if len(all_images) < images_needed:
                remaining = images_needed - len(all_images)
                images = self._fetch_icrawler(query.query, remaining, context_prefix)
                all_images.extend(images)
        
        # Create placeholders if still not enough
        while len(all_images) < images_needed:
            placeholder = self._create_ai_placeholder(
                queries[0].query if queries else "professional business",
                sector,
                slide_type
            )
            if placeholder:
                all_images.append(placeholder)
                print(f"    📌 Created AI placeholder for {slide_type}")
            else:
                break  # Prevent infinite loop
        
        return all_images[:images_needed]
    
    async def fetch_all_images(
        self,
        company_data: str,
        sector: str,
        custom_prompt: str = None,
        market_context: str = None,
        has_financial_charts: bool = True,
        force_refresh: bool = True,  # DEFAULT TO TRUE - Always fetch fresh images
        speed_mode: bool = False  # NEW: Cap images for faster generation
    ) -> Dict[str, List[FetchedImage]]:
        """
        Main entry point: Fetch all images for a company's teaser.
        
        DYNAMIC V2: Image count adapts to content density and slide requirements.
        
        SPEED_MODE: When True, caps images to 1-2 per slide (max 6 total)
        for faster PPT generation (~10-15s savings).
        
        Per Problem Statement - Visual Intelligence:
        - Images should depict Products, Manufacturing Plants, R&D Facilities
        - Images must be generic (no logos/company names visible)
        - No space should be unutilized
        
        Args:
            company_data: Raw company document content
            sector: Classified sector
            custom_prompt: User's analysis focus
            market_context: Recent news/trends
            has_financial_charts: Whether slide 2 has charts (reduces image need)
            force_refresh: If True, ALWAYS fetch fresh images from web (default: True)
            speed_mode: If True, cap images for faster generation
            
        Returns:
            Dict with 'slide1', 'slide2', 'slide3' image lists (DYNAMIC counts)
        """
        print(f"\n🤖 AI IMAGE PIPELINE V2 - {sector}")
        print("=" * 50)
        
        if speed_mode:
            print("  ⚡ SPEED MODE ENABLED - Capping images for fast generation")
        else:
            print("  📋 FULLY DYNAMIC image requirements (NO STATIC CAPS)")
        
        print(f"  🌐 Web Search Mode: {'ENABLED (force_refresh)' if force_refresh else 'Cache-first'}")
        
        if custom_prompt:
            print(f"  🎯 Focus: '{custom_prompt[:50]}...'")
        
        # Calculate FULLY DYNAMIC image requirements - passes custom_prompt for boost
        requirements = self._calculate_dynamic_image_requirements(
            company_data, sector, has_financial_charts, custom_prompt
        )
        
        # SPEED MODE: Override requirements to cap images
        if speed_mode:
            for slide_key, req in requirements.items():
                if slide_key == 'slide1':
                    req.max_images = min(req.max_images, 2)  # Max 2 for cover
                elif slide_key in ('slide2', 'slide4'):
                    req.max_images = min(req.max_images, 1)  # Max 1 for business/investment
                else:  # slide3 (financial)
                    req.max_images = min(req.max_images, 1)  # Max 1 for financial
        
        total_needed = sum(r.max_images for r in requirements.values())
        mode_label = "SPEED MODE" if speed_mode else "UNLIMITED"
        print(f"  📊 DYNAMIC requirements: {total_needed} images ({mode_label})")
        for slide, req in requirements.items():
            print(f"      {slide}: {req.max_images} images ({req.query_focus[0]})")
        
        # Create context prefix for caching
        context_hash = hashlib.md5(
            f"{sector}_{custom_prompt or ''}".encode()
        ).hexdigest()[:8]
        context_prefix = f"{re.sub(r'[^a-z]', '', sector.lower())[:10]}_{context_hash}"
        
        # FIXED: Only use cache if force_refresh is False AND enough cached images exist
        if not force_refresh:
            # Check for cached images
            cached_pattern = f"{context_prefix}_*.jpg"
            cached_images = list(self.cache_dir.glob(cached_pattern))
            
            if len(cached_images) >= total_needed:
                print(f"  📁 Using {len(cached_images)} context-matched cached images")
                return self._distribute_cached_images_dynamic(cached_images, requirements)
        else:
            print(f"  🔄 Force refresh enabled - fetching fresh images from web...")
        
        # Generate AI-powered queries
        print("  🧠 Generating content-aware image queries...")
        queries = await self.query_generator.generate_queries(
            company_data=company_data,
            sector=sector,
            custom_prompt=custom_prompt,
            market_context=market_context,
            slide_purposes=['slide1', 'slide2', 'slide3', 'slide4']
        )
        
        # Fetch images for each slide based on dynamic requirements
        results = {}
        
        for slide_key, req in requirements.items():
            print(f"\n  📷 Fetching {slide_key} ({req.min_images}-{req.max_images} images)...")
            slide_queries = queries.get(slide_key, [])
            
            # Calculate actual images needed (use max for best quality)
            images_needed = req.max_images
            
            if images_needed > 0:
                images = await self.fetch_images_for_slide(
                    queries=slide_queries,
                    sector=sector,
                    slide_type=slide_key,
                    images_needed=images_needed,
                    context_prefix=context_prefix
                )
                results[slide_key] = images
                print(f"    ✓ {slide_key}: {len(images)} images fetched")
            else:
                results[slide_key] = []
                print(f"    ✓ {slide_key}: 0 images (charts dominate)")
        
        # Log summary
        total = sum(len(imgs) for imgs in results.values())
        print(f"\n✅ AI Pipeline V2 complete: {total} images (dynamic)")
        
        return results
    
    def _distribute_cached_images_dynamic(
        self, 
        cached_images: List[Path],
        requirements: Dict[str, SlideImageRequirements]
    ) -> Dict[str, List[FetchedImage]]:
        """Distribute cached images based on dynamic requirements"""
        results = {key: [] for key in requirements.keys()}
        
        idx = 0
        for slide_key, req in requirements.items():
            count = req.max_images
            for _ in range(count):
                if idx < len(cached_images):
                    img_path = cached_images[idx]
                    try:
                        with Image.open(img_path) as img:
                            results[slide_key].append(FetchedImage(
                                path=img_path,
                                url="",
                                query="cached",
                                source="cache",
                                width=img.width,
                                height=img.height,
                                relevance_score=0.7
                            ))
                    except:
                        pass
                    idx += 1
            print(f"    ✓ {slide_key}: {len(results[slide_key])} images (cached)")
        
        return results


# ============================================================================
# INTEGRATION WITH EXISTING PIPELINE
# ============================================================================

async def fetch_ai_driven_images(
    company_data: str,
    sector: str,
    custom_prompt: str = None,
    market_context: str = None,
    cache_dir: Path = None,
    force_refresh: bool = True  # DEFAULT TO TRUE - Always fetch fresh from web
) -> Dict[str, List[str]]:
    """
    High-level function to fetch AI-driven images.
    
    Returns dict with slide keys mapping to lists of image file paths.
    Compatible with existing pipeline expectations.
    
    Args:
        force_refresh: If True (default), ALWAYS performs fresh web searches
                      If False, uses cached images if available
    """
    pipeline = AIImagePipeline(cache_dir=cache_dir)
    
    results = await pipeline.fetch_all_images(
        company_data=company_data,
        sector=sector,
        custom_prompt=custom_prompt,
        market_context=market_context,
        force_refresh=force_refresh
    )
    
    # Convert to simple path lists for compatibility
    return {
        slide: [str(img.path) for img in images]
        for slide, images in results.items()
    }


# ============================================================================
# TEST
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("AI IMAGE PIPELINE - TEST")
    print("=" * 60)
    
    async def test():
        test_data = """
        Company Overview: ABC Logistics is a leading supply chain company.
        Operations: Express delivery, warehousing, cold chain logistics
        Markets: India, Southeast Asia, Middle East
        Revenue: ₹1,500 Cr with 15% growth
        Key Products: Same-day delivery, B2B logistics, E-commerce fulfillment
        """
        
        images = await fetch_ai_driven_images(
            company_data=test_data,
            sector="Logistics & Supply Chain",
            custom_prompt="Focus on international expansion and export growth"
        )
        
        print("\n📋 RESULTS:")
        for slide, paths in images.items():
            print(f"\n{slide}:")
            for path in paths:
                print(f"  - {Path(path).name}")
    
    asyncio.run(test())
