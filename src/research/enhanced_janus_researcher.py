"""
Enhanced Web Research Engine with Janus AI
==========================================

Fine-tuned web scraper with:
1. Intelligent query generation using Janus
2. Multi-source aggregation and validation
3. Structured data extraction with high precision
4. Advanced confidence scoring
5. Market intelligence synthesis
6. UNIQUENESS: Query variation for fresh results every run

Author: Kelp M&A Team
"""

import asyncio
import aiohttp
import json
import re
import time
import random
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse, quote_plus
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Try importing dependencies
try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

try:
    # Try new ddgs package first, fall back to old duckduckgo_search
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS
    HAS_DDGS = True
except ImportError:
    HAS_DDGS = False

try:
    from src.vision.janus_engine import get_janus_engine
    HAS_JANUS = True
except ImportError:
    HAS_JANUS = False

# Import uniqueness engine for query variation
try:
    from src.utils.uniqueness_engine import get_uniqueness_engine
    HAS_UNIQUENESS = True
except ImportError:
    HAS_UNIQUENESS = False

# Query variation tokens for unique searches
QUERY_VARIATION_TOKENS = [
    "latest", "recent", "current", "updated", "2024", "2025", "2026",
    "comprehensive", "detailed", "complete", "full", "analysis", "report"
]


def add_query_uniqueness(query: str) -> str:
    """Add variation tokens to ensure unique web search results"""
    # Add a random variation token
    token = random.choice(QUERY_VARIATION_TOKENS)
    year = datetime.now().year
    
    # Random placement
    if random.random() > 0.5:
        return f"{token} {query} {year}"
    else:
        return f"{query} {token}"


@dataclass
class ExtractedFact:
    """A single fact extracted from web content"""
    fact: str
    value: Any
    source_url: str
    source_domain: str
    confidence: float  # 0.0 to 1.0
    fact_type: str  # 'metric', 'description', 'news', 'trend', 'competitor'
    extraction_method: str  # 'regex', 'llm', 'structured'


@dataclass
class AggregatedData:
    """Data aggregated from multiple sources"""
    key: str
    values: List[Tuple[Any, str, float]]  # (value, source, confidence)
    consensus_value: Any = None
    consensus_confidence: float = 0.0
    
    def compute_consensus(self):
        """Compute consensus value from multiple sources"""
        if not self.values:
            return
        
        # If all values are similar strings, take the most common
        # If numeric, take weighted average by confidence
        value_counts = {}
        total_confidence = 0
        
        for value, source, conf in self.values:
            str_val = str(value).lower().strip()
            if str_val not in value_counts:
                value_counts[str_val] = {'count': 0, 'conf': 0, 'original': value}
            value_counts[str_val]['count'] += 1
            value_counts[str_val]['conf'] += conf
            total_confidence += conf
        
        # Best value is highest (count * confidence)
        best = max(value_counts.items(), key=lambda x: x[1]['count'] * x[1]['conf'])
        self.consensus_value = best[1]['original']
        self.consensus_confidence = min(1.0, best[1]['conf'] / max(1, len(self.values)) + 
                                         (best[1]['count'] / len(self.values)) * 0.3)


class EnhancedJanusResearcher:
    """
    Enhanced web researcher with Janus AI at the core.
    
    Key improvements:
    1. Intelligent query generation based on M&A teaser requirements
    2. Multi-pass extraction (regex + LLM + validation)
    3. Cross-source validation for higher confidence
    4. Structured prompts optimized for Janus
    """
    
    # Janus prompt templates optimized for accuracy
    PROMPTS = {
        "query_generation": """You are an expert M&A research analyst. Generate precise search queries to find company information.

COMPANY: {company_name}
SECTOR: {sector}
RESEARCH GOAL: Find data for M&A investment teaser

Generate 8 highly specific search queries. Each query should target DIFFERENT information:
1. Company official overview/about
2. Financial performance (revenue, profit, growth)
3. Products and services portfolio
4. Recent news and developments
5. Industry position and competitors
6. Key executives and leadership
7. Geographic presence and operations
8. Investment/funding history

Return ONLY a JSON array of search query strings:
["query1", "query2", ...]""",

        "extract_company_data": """You are extracting PRECISE company information for an M&A investment teaser.

COMPANY: {company_name}
SECTOR: {sector}

SOURCE CONTENT:
{content}

TASK: Extract ONLY factual information that appears in the source. Do NOT fabricate.

Extract and return JSON:
{{
    "company_description": "2-3 sentence professional description (ONLY from source)",
    "founded_year": "year if mentioned, else null",
    "headquarters": "location if mentioned, else null",
    "products_services": ["list of specific products/services mentioned"],
    "key_metrics": {{
        "revenue": "exact figure with currency/period if found, else null",
        "revenue_growth": "percentage if found, else null",
        "employees": "count if found, else null",
        "market_share": "percentage if found, else null",
        "profit_margin": "percentage if found, else null",
        "other_metrics": {{"metric_name": "value"}}
    }},
    "geographic_presence": ["list of countries/regions mentioned"],
    "key_clients": ["client names if mentioned"],
    "certifications": ["certifications/awards mentioned"],
    "recent_news": ["recent developments/announcements"],
    "competitors": ["competitors mentioned"],
    "extraction_confidence": "high/medium/low based on source quality"
}}

CRITICAL: Only include data EXPLICITLY stated in the source. Use null for missing data.""",

        "validate_and_merge": """You are validating and merging company data from multiple sources.

COMPANY: {company_name}

DATA FROM MULTIPLE SOURCES:
{multi_source_data}

TASK: Create a VALIDATED, MERGED dataset. For each field:
1. If multiple sources agree, confidence is HIGH
2. If sources conflict, note the conflict and pick most reliable
3. If only one source, confidence is MEDIUM
4. If no source, mark as null

Return JSON:
{{
    "merged_data": {{
        "company_description": "best description",
        "products_services": ["merged list"],
        "key_metrics": {{"metric": {{"value": "X", "confidence": "high/medium/low", "sources": 2}}}},
        "geographic_presence": ["merged list"],
        "recent_news": ["merged list"],
        "competitors": ["merged list"]
    }},
    "data_quality_score": 0.0-1.0,
    "quality_notes": "explanation of data quality"
}}""",

        "market_intelligence": """You are a senior market research analyst extracting market intelligence.

SECTOR: {sector}
SEARCH FOCUS: {focus}

SOURCE CONTENT:
{content}

Extract market intelligence for M&A analysis:
{{
    "market_size": {{"value": "exact figure", "year": "year", "currency": "USD/INR", "confidence": "high/medium/low"}},
    "market_growth": {{"cagr": "percentage", "period": "start-end year", "confidence": "high/medium/low"}},
    "key_trends": [
        {{"trend": "description", "impact": "high/medium/low", "source_quote": "exact quote from source"}}
    ],
    "competitive_landscape": {{
        "market_leaders": ["company names with market share if available"],
        "consolidation_activity": "description of M&A activity",
        "entry_barriers": ["list of barriers"]
    }},
    "growth_drivers": [
        {{"driver": "description", "quantification": "numbers if available"}}
    ],
    "risks": [
        {{"risk": "description", "severity": "high/medium/low"}}
    ],
    "investment_thesis_points": ["key points for investors"],
    "extraction_confidence": "high/medium/low"
}}

ONLY include data from the source. Use null for unavailable data.""",

        "news_extraction": """Extract recent news and developments about {company_name}.

SOURCE CONTENT:
{content}

Return JSON array of news items:
[
    {{
        "headline": "news headline",
        "date": "date if mentioned (YYYY-MM-DD format)",
        "summary": "1-2 sentence summary",
        "relevance": "high/medium/low for M&A",
        "type": "financial/product/partnership/expansion/leadership/other"
    }}
]

Only include news from the last 2 years. Return empty array if no relevant news."""
    }
    
    def __init__(self):
        self.janus = get_janus_engine() if HAS_JANUS else None
        self.session: Optional[aiohttp.ClientSession] = None
        self._last_request = 0
        self._min_interval = 0.3
        
        # Import confidence scoring
        try:
            from src.research.confidence_scorer import (
                ResearchSession, ExtractedFact, SourceQuality,
                create_source_quality, calculate_fact_confidence,
                get_domain_authority, generate_quality_report
            )
            self.ResearchSession = ResearchSession
            self.ExtractedFact = ExtractedFact
            self.create_source_quality = create_source_quality
            self.calculate_fact_confidence = calculate_fact_confidence
            self.get_domain_authority = get_domain_authority
            self.generate_quality_report = generate_quality_report
            self._has_confidence_scoring = True
        except ImportError:
            self._has_confidence_scoring = False
        
        # Headers for web requests
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        }
        
        # Cache for extracted data - CLEARED ON INIT for fresh research
        self._extraction_cache = {}
        
        # Research session for confidence tracking
        self._current_session = None
        
        print("  🔬 Enhanced Janus Researcher initialized (with confidence scoring)")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=20, connect=8)
            connector = aiohttp.TCPConnector(limit=15, limit_per_host=3)
            self.session = aiohttp.ClientSession(
                timeout=timeout,
                connector=connector,
                headers=self.headers
            )
        return self.session
    
    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def _rate_limit(self):
        elapsed = time.time() - self._last_request
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)
        self._last_request = time.time()
    
    def _call_janus(self, prompt: str, temperature: float = 0.2, max_tokens: int = 1000) -> str:
        """Call Janus with optimized parameters for factual extraction"""
        if not self.janus or not self.janus.is_available():
            return ""
        
        try:
            return self.janus.generate_text(prompt, temperature=temperature, max_tokens=max_tokens)
        except Exception as e:
            print(f"      ⚠ Janus error: {e}")
            return ""
    
    # =========================================================================
    # INTELLIGENT QUERY GENERATION
    # =========================================================================
    
    async def generate_smart_queries(
        self,
        company_name: str,
        sector: str = "",
        research_focus: str = "comprehensive"
    ) -> List[str]:
        """Generate intelligent search queries using Janus"""
        
        # First, use Janus to generate targeted queries
        prompt = self.PROMPTS["query_generation"].format(
            company_name=company_name,
            sector=sector or "general business"
        )
        
        response = self._call_janus(prompt, temperature=0.3, max_tokens=500)
        
        queries = []
        
        # Parse Janus response with robust JSON handling
        try:
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                json_str = json_match.group()
                # Clean common LLM JSON issues
                json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas
                json_str = re.sub(r',\s*}', '}', json_str)
                # Fix single quotes if used
                if json_str.count("'") > json_str.count('"'):
                    json_str = json_str.replace("'", '"')
                queries = json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"  ⚠ AI query generation error: {e}")
            # Try to extract query strings using regex as fallback
            query_matches = re.findall(r'"([^"]+(?:company|overview|revenue|products|news|market)[^"]*)"', response, re.IGNORECASE)
            if query_matches:
                queries = query_matches[:8]
        except Exception as e:
            print(f"  ⚠ Query generation error: {e}")
        
        # Add fallback queries if Janus didn't generate enough
        fallback_queries = [
            f"{company_name} company overview about",
            f"{company_name} revenue financial results annual report",
            f"{company_name} products services business",
            f"{company_name} news announcements 2024 2025",
            f"{company_name} {sector} industry position market share",
            f"{company_name} employees headquarters locations",
            f'"{company_name}" investor relations',
            f"{company_name} latest developments expansion",
        ]
        
        # Merge and dedupe
        all_queries = queries + [q for q in fallback_queries if q not in queries]
        
        # UNIQUENESS: Shuffle and add variation to ensure different results each run
        random.shuffle(all_queries)
        
        return all_queries[:10]
    
    # =========================================================================
    # MULTI-SOURCE SEARCH
    # =========================================================================
    
    async def search_multiple_sources(
        self,
        query: str,
        max_results: int = 8
    ) -> List[Dict]:
        """Search using multiple methods for redundancy - REAL WEB SEARCH"""
        
        results = []
        
        # UNIQUENESS: Add variation to query for fresh results
        varied_query = add_query_uniqueness(query)
        
        print(f"    🔎 LIVE WEB SEARCH: '{varied_query[:45]}...'")
        
        # Method 1: DuckDuckGo text search (with retry)
        if HAS_DDGS:
            for attempt in range(2):
                try:
                    await asyncio.sleep(0.5 + attempt * 0.5)  # Progressive delay
                    ddgs = DDGS()
                    # Use varied query for unique results
                    ddgs_results = list(ddgs.text(varied_query, max_results=max_results, safesearch='off'))
                    for r in ddgs_results:
                        results.append({
                            'url': r.get('href', ''),
                            'title': r.get('title', ''),
                            'snippet': r.get('body', ''),
                            'source': 'duckduckgo'
                        })
                    if results:
                        print(f"      ✓ DuckDuckGo: {len(results)} results")
                        break
                except Exception as e:
                    if attempt == 1:
                        print(f"      ⚠ DDG search failed: {str(e)[:50]}")
                    await asyncio.sleep(1.0)
        
        # Method 2: DuckDuckGo news search for recent info
        if HAS_DDGS and ('news' in varied_query.lower() or 'recent' in varied_query.lower() or 'latest' in varied_query.lower()):
            try:
                await asyncio.sleep(0.5)
                ddgs = DDGS()
                news_results = list(ddgs.news(varied_query, max_results=max_results // 2, safesearch='off'))
                for r in news_results:
                    results.append({
                        'url': r.get('url', ''),
                        'title': r.get('title', ''),
                        'snippet': r.get('body', ''),
                        'source': 'duckduckgo_news',
                        'date': r.get('date', '')
                    })
            except:
                pass
        
        # Method 3: Direct known URLs for common companies
        if len(results) < 3:
            company_lower = query.lower()
            direct_urls = []
            
            # Try to construct likely URLs
            company_clean = re.sub(r'\s+(limited|ltd|pvt|private|inc|corp)\.?$', '', query.split()[0], flags=re.IGNORECASE)
            company_slug = company_clean.lower().replace(' ', '')
            
            if company_slug:
                direct_urls.extend([
                    f"https://www.{company_slug}.com",
                    f"https://www.{company_slug}.in",
                    f"https://en.wikipedia.org/wiki/{company_clean.replace(' ', '_')}",
                ])
            
            for url in direct_urls:
                results.append({
                    'url': url,
                    'title': f"Direct: {url}",
                    'snippet': '',
                    'source': 'direct'
                })
        
        # Deduplicate by URL
        seen = set()
        unique = []
        for r in results:
            url = r.get('url', '')
            if url and url not in seen and len(url) < 300:
                seen.add(url)
                unique.append(r)
        
        return unique
    
    # =========================================================================
    # CONTENT FETCHING WITH SMART EXTRACTION
    # =========================================================================
    
    async def fetch_and_extract(
        self,
        url: str,
        company_name: str,
        sector: str = "",
        search_query: str = ""
    ) -> Optional[Dict]:
        """Fetch webpage and extract structured data with quality scoring"""
        
        await self._rate_limit()
        
        # Skip problematic URLs
        skip_patterns = [
            'facebook.com', 'twitter.com', 'linkedin.com/in/', 
            'instagram.com', 'youtube.com', '.pdf', '.doc',
            'login', 'signin', 'signup'
        ]
        if any(p in url.lower() for p in skip_patterns):
            return None
        
        import time
        start_time = time.time()
        
        try:
            session = await self._get_session()
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
            
            async with session.get(url, allow_redirects=True, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return None
                
                content_type = resp.headers.get('content-type', '')
                if 'text/html' not in content_type and 'application/xhtml' not in content_type:
                    return None
                
                html = await resp.text()
                
                if not HAS_BS4:
                    return None
                
                soup = BeautifulSoup(html, 'html.parser')
                
                # Remove noise
                for tag in soup(['script', 'style', 'nav', 'footer', 'header', 
                               'aside', 'iframe', 'noscript', 'form', 'ad', 'advertisement']):
                    tag.decompose()
                
                # Get title
                title = ""
                title_tag = soup.find('title')
                if title_tag:
                    title = title_tag.get_text(strip=True)
                
                # Smart content extraction
                content = self._extract_main_content(soup)
                
                if len(content) < 100:
                    return None
                
                fetch_time_ms = (time.time() - start_time) * 1000
                
                # Create source quality assessment if confidence scoring is available
                source_quality = None
                if self._has_confidence_scoring:
                    source_quality = self.create_source_quality(
                        url=url,
                        content=content,
                        search_query=search_query or company_name,
                        company_name=company_name,
                        fetch_time_ms=fetch_time_ms,
                        extraction_success=True
                    )
                    quality_indicator = "🟢" if source_quality.overall_score >= 0.7 else "🟡" if source_quality.overall_score >= 0.5 else "🔴"
                    print(f"      {quality_indicator} Source quality: {source_quality.overall_score:.0%} (auth:{source_quality.authority_score:.0%}, fresh:{source_quality.freshness_score:.0%})")
                
                # Extract structured data
                extracted = {
                    'url': url,
                    'domain': urlparse(url).netloc,
                    'title': title,
                    'raw_content': content[:8000],
                    'metrics': self._extract_metrics_regex(content),
                    'dates': self._extract_dates(content),
                    'entities': self._extract_entities(content, company_name),
                    'source_quality': source_quality,
                    'fetch_time_ms': fetch_time_ms
                }
                
                return extracted
                
        except Exception as e:
            return None
    
    def _extract_main_content(self, soup) -> str:
        """Extract main content with priority on article/main areas"""
        
        # Priority containers
        for selector in ['article', 'main', '[role="main"]', '.content', 
                        '.article-body', '.post-content', '#content']:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(separator=' ', strip=True)
                if len(text) > 200:
                    return re.sub(r'\s+', ' ', text)
        
        # Fallback to body
        body = soup.find('body')
        if body:
            text = body.get_text(separator=' ', strip=True)
            return re.sub(r'\s+', ' ', text)
        
        return ""
    
    def _extract_metrics_regex(self, text: str) -> Dict[str, List[str]]:
        """Extract metrics using regex patterns"""
        
        metrics = {
            'revenue': [],
            'growth': [],
            'market_size': [],
            'employees': [],
            'margins': [],
            'percentages': [],
            'currency_values': []
        }
        
        patterns = {
            'revenue': [
                r'(?:revenue|sales|turnover)[\s:]*(?:of|was|is|reached)?[\s]*[\$₹€]?\s*([\d,.]+)\s*(?:billion|million|crore|Bn|B|M|Cr|lakh)',
                r'[\$₹€]\s*([\d,.]+)\s*(?:billion|million|B|M)\s*(?:in\s+)?(?:revenue|sales)',
            ],
            'growth': [
                r'(\d+(?:\.\d+)?)\s*%\s*(?:growth|CAGR|increase|grew)',
                r'(?:growth|CAGR)[\s:]*(?:of|at|was)?[\s]*([\d.]+)\s*%',
                r'(?:grew|increased|rose)[\s]*(?:by)?[\s]*([\d.]+)\s*%',
            ],
            'market_size': [
                r'(?:market\s+size|market\s+worth|valued\s+at)[\s:]*[\$₹€]?\s*([\d,.]+)\s*(?:billion|million|trillion|B|M|T)',
            ],
            'employees': [
                r'([\d,]+)\s*(?:employees|workforce|staff|people|associates)',
                r'(?:employs?|workforce\s+of)[\s:]*([\d,]+)',
            ],
            'margins': [
                r'(?:EBITDA|operating|profit|net|gross)\s*margin[\s:]*(?:of|at|was)?[\s]*([\d.]+)\s*%',
            ]
        }
        
        for metric_type, pattern_list in patterns.items():
            for pattern in pattern_list:
                matches = re.findall(pattern, text, re.IGNORECASE)
                metrics[metric_type].extend(matches[:3])
        
        # General percentage extraction
        metrics['percentages'] = re.findall(r'(\d+(?:\.\d+)?)\s*%', text)[:10]
        
        # Currency values
        metrics['currency_values'] = re.findall(
            r'[\$₹€]\s*([\d,.]+)\s*(?:billion|million|crore|B|M|Cr|lakh|thousand|K)?',
            text, re.IGNORECASE
        )[:10]
        
        return metrics
    
    def _extract_dates(self, text: str) -> List[str]:
        """Extract dates from text"""
        patterns = [
            r'(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}',
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',
            r'(?:Q[1-4]|FY)\s*\d{2,4}',
            r'\b20\d{2}\b',
        ]
        
        dates = []
        for pattern in patterns:
            dates.extend(re.findall(pattern, text, re.IGNORECASE)[:5])
        
        return dates
    
    def _extract_entities(self, text: str, company_name: str) -> Dict[str, List[str]]:
        """Extract named entities relevant to M&A"""
        
        entities = {
            'companies': [],
            'locations': [],
            'people': []
        }
        
        # Common company suffixes
        company_pattern = r'([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+(?:Ltd|Limited|Inc|Corp|Corporation|Co|Company|Group|Holdings|Pvt|Private)'
        companies = re.findall(company_pattern, text)
        entities['companies'] = [c for c in companies if c.lower() not in company_name.lower()][:10]
        
        # Locations (basic)
        location_keywords = ['headquartered in', 'based in', 'offices in', 'operations in', 'presence in']
        for keyword in location_keywords:
            pattern = f'{keyword}\\s+([A-Z][a-zA-Z]+(?:,?\\s+[A-Z][a-zA-Z]+)*)'
            matches = re.findall(pattern, text, re.IGNORECASE)
            entities['locations'].extend(matches[:3])
        
        return entities
    
    # =========================================================================
    # JANUS-POWERED STRUCTURED EXTRACTION
    # =========================================================================
    
    async def extract_with_janus(
        self,
        content: str,
        company_name: str,
        sector: str,
        extraction_type: str = "company"
    ) -> Dict:
        """Use Janus for intelligent structured extraction"""
        
        if extraction_type == "company":
            prompt = self.PROMPTS["extract_company_data"].format(
                company_name=company_name,
                sector=sector,
                content=content[:6000]
            )
        elif extraction_type == "market":
            prompt = self.PROMPTS["market_intelligence"].format(
                sector=sector,
                focus="M&A investment analysis",
                content=content[:6000]
            )
        elif extraction_type == "news":
            prompt = self.PROMPTS["news_extraction"].format(
                company_name=company_name,
                content=content[:4000]
            )
        else:
            return {}
        
        response = self._call_janus(prompt, temperature=0.1, max_tokens=1200)
        
        try:
            json_match = re.search(r'\{[\s\S]*\}|\[[\s\S]*\]', response)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {}
    
    # =========================================================================
    # MULTI-SOURCE AGGREGATION & VALIDATION
    # =========================================================================
    
    async def aggregate_and_validate(
        self,
        extractions: List[Dict],
        company_name: str
    ) -> Tuple[Dict, float]:
        """Aggregate data from multiple sources and compute confidence"""
        
        if not extractions:
            return {}, 0.0
        
        # Collect all values for each field
        aggregated = {}
        
        field_mappings = [
            ('company_description', 'description'),
            ('products_services', 'products'),
            ('key_metrics', 'metrics'),
            ('geographic_presence', 'geography'),
            ('recent_news', 'news'),
            ('competitors', 'competitors')
        ]
        
        for source_field, agg_field in field_mappings:
            values = []
            for ext in extractions:
                val = ext.get(source_field)
                if val:
                    if isinstance(val, list):
                        values.extend(val)
                    elif isinstance(val, dict):
                        values.append(val)
                    else:
                        values.append(val)
            
            if values:
                aggregated[agg_field] = values
        
        # Use Janus to merge and validate
        if len(extractions) > 1 and self.janus:
            multi_source_json = json.dumps(extractions[:5], indent=2, default=str)
            
            prompt = self.PROMPTS["validate_and_merge"].format(
                company_name=company_name,
                multi_source_data=multi_source_json[:5000]
            )
            
            response = self._call_janus(prompt, temperature=0.1, max_tokens=1500)
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    merged = json.loads(json_match.group())
                    confidence = merged.get('data_quality_score', 0.5)
                    return merged.get('merged_data', aggregated), confidence
            except:
                pass
        
        # Calculate confidence based on source count and data completeness
        confidence = self._calculate_confidence(aggregated, len(extractions))
        
        return aggregated, confidence
    
    def _calculate_confidence(self, data: Dict, source_count: int) -> float:
        """Calculate confidence score based on data quality"""
        
        score = 0.0
        
        # Source count factor (up to 0.3)
        score += min(0.3, source_count * 0.1)
        
        # Data completeness factors
        if data.get('description'):
            if isinstance(data['description'], list):
                score += 0.15 if len(data['description']) > 1 else 0.1
            else:
                score += 0.15
        
        if data.get('products'):
            products = data['products']
            if isinstance(products, list):
                score += min(0.15, len(products) * 0.03)
        
        if data.get('metrics'):
            metrics = data['metrics']
            if isinstance(metrics, list):
                score += min(0.2, len(metrics) * 0.05)
            elif isinstance(metrics, dict):
                filled = sum(1 for v in metrics.values() if v)
                score += min(0.2, filled * 0.04)
        
        if data.get('geography'):
            score += min(0.1, len(data['geography']) * 0.03)
        
        if data.get('news'):
            score += min(0.1, len(data['news']) * 0.025)
        
        return min(1.0, score)
    
    # =========================================================================
    # MAIN RESEARCH PIPELINE
    # =========================================================================
    
    async def research_company(
        self,
        company_name: str,
        sector: str = "",
        depth: str = "thorough"
    ) -> Tuple[Dict, float, List[str]]:
        """
        Main research pipeline for a company with confidence tracking.
        
        Returns:
            (aggregated_data, confidence_score, sources_list)
        """
        
        print(f"\n🔬 ENHANCED RESEARCH: {company_name}")
        print("=" * 55)
        
        # Initialize research session for confidence tracking
        from datetime import datetime
        if self._has_confidence_scoring:
            self._current_session = self.ResearchSession(
                company_name=company_name,
                sector=sector,
                start_time=datetime.now().isoformat()
            )
        
        # DYNAMIC configuration based on content complexity - NO STATIC CAPS
        # Calculate dynamic parameters based on company name complexity and sector
        name_complexity = len(company_name.split()) + (1 if any(c in company_name.lower() for c in ['limited', 'pvt', 'ltd', 'inc']) else 0)
        sector_complexity = len(sector.split()) if sector else 1
        
        # Base depth multipliers - scales with content
        depth_multipliers = {
            "quick": 1.0,
            "standard": 1.5,
            "thorough": 2.0,
            "exhaustive": 3.0,
            "unlimited": 5.0  # New: No practical limit
        }
        multiplier = depth_multipliers.get(depth, 2.0)
        
        # Dynamic calculation - scales infinitely with content
        base_queries = max(4, name_complexity + sector_complexity)
        config = {
            "queries": int(base_queries * multiplier),  # No cap
            "sources_per_query": int(3 + multiplier * 2),  # Scales with depth
            "max_fetch": int(base_queries * multiplier * 3)  # 3x query count, no cap
        }
        
        print(f"  📊 DYNAMIC CONFIG: {config['queries']} queries, {config['sources_per_query']} sources/query, {config['max_fetch']} max fetch (NO CAPS)")
        
        # Step 1: Generate smart queries - NO LIMIT on queries
        print("  🧠 Generating intelligent search queries (DYNAMIC - no limit)...")
        queries = await self.generate_smart_queries(company_name, sector)
        # Use all generated queries up to dynamic config, but allow more if AI generates them
        max_queries = max(config["queries"], len(queries))  # Take the larger of the two
        queries = queries[:max_queries]
        print(f"     Generated {len(queries)} targeted queries (dynamic)")
        
        # Step 2: Search multiple sources
        print("  🔍 Searching across sources...")
        all_results = []
        query_for_result = {}  # Track which query produced which result
        for query in queries:
            results = await self.search_multiple_sources(query, config["sources_per_query"])
            for r in results:
                r['_search_query'] = query  # Tag with query
            all_results.extend(results)
            await asyncio.sleep(0.2)  # Rate limiting
        
        # Deduplicate
        seen_urls = set()
        unique_results = []
        for r in all_results:
            url = r.get('url', '')
            if url and url not in seen_urls and len(url) < 500:
                seen_urls.add(url)
                unique_results.append(r)
        
        print(f"     Found {len(unique_results)} unique sources")
        
        # Step 3: Fetch and extract from ALL unique sources - NO STATIC LIMIT
        # Dynamic limit based on available sources and quality threshold
        effective_max = min(len(unique_results), max(config["max_fetch"], len(unique_results)))  # Process ALL available
        print(f"  📖 Fetching and analyzing {effective_max} sources (DYNAMIC - no static cap)...")
        
        fetch_results = []
        for result in unique_results[:effective_max]:
            url = result.get('url', '')
            search_query = result.get('_search_query', company_name)
            try:
                extracted = await self.fetch_and_extract(url, company_name, sector, search_query)
                if extracted:
                    fetch_results.append(extracted)
                    # Track source quality in session
                    if self._has_confidence_scoring and extracted.get('source_quality'):
                        self._current_session.sources.append(extracted['source_quality'])
                    print(f"     ✓ {extracted['domain'][:30]}")
            except Exception as e:
                continue
        
        print(f"     Successfully analyzed {len(fetch_results)} pages")
        
        # Step 4: Janus-powered extraction from each source with confidence tracking
        print("  🤖 AI-powered data extraction with confidence scoring...")
        
        extractions = []
        for fetched in fetch_results[:10]:
            ext = await self.extract_with_janus(
                fetched['raw_content'],
                company_name,
                sector,
                "company"
            )
            if ext:
                ext['source_url'] = fetched['url']
                ext['source_domain'] = fetched['domain']
                ext['regex_metrics'] = fetched['metrics']
                ext['source_quality'] = fetched.get('source_quality')
                extractions.append(ext)
                
                # Add extracted facts to session with confidence
                if self._has_confidence_scoring and fetched.get('source_quality'):
                    self._add_extraction_to_session(ext, fetched['source_quality'])
        
        print(f"     Extracted structured data from {len(extractions)} sources")
        
        # Step 5: Aggregate and validate
        print("  ✅ Cross-validating and merging data...")
        
        aggregated, confidence = await self.aggregate_and_validate(extractions, company_name)
        
        # Calculate final confidence using session if available
        if self._has_confidence_scoring and self._current_session:
            session_confidence = self._current_session.calculate_overall_confidence()
            # Blend session confidence with aggregation confidence
            confidence = (confidence + session_confidence) / 2
            print(f"     📈 Session has {len(self._current_session.facts)} tracked facts")
        
        # Collect sources with quality info
        sources = []
        for e in extractions:
            sq = e.get('source_quality')
            if sq:
                quality_pct = f"{sq.overall_score:.0%}"
            else:
                quality_pct = "?"
            sources.append(f"[{quality_pct}] {e.get('source_domain', 'unknown')}: {e.get('source_url', '')[:60]}")
        
        print(f"\n  📊 Research Confidence: {confidence:.0%}")
        
        # Generate quality report if available
        if self._has_confidence_scoring and self._current_session:
            report = self.generate_quality_report(self._current_session)
            print("\n" + report)
        
        return aggregated, confidence, sources
    
    def _add_extraction_to_session(self, extraction: Dict, source_quality: 'SourceQuality') -> None:
        """Add extracted facts to the research session with proper confidence"""
        if not self._has_confidence_scoring:
            return
        
        # Map extraction fields to fact types
        fact_mappings = [
            ('company_description', 'description', 'description'),
            ('revenue', 'metric', 'revenue'),
            ('growth_rate', 'metric', 'growth'),
            ('employees', 'metric', 'employees'),
            ('market_share', 'metric', 'market_share'),
            ('products_services', 'product', 'products'),
            ('certifications', 'certification', 'certifications'),
            ('geographic_presence', 'description', 'geography'),
        ]
        
        for ext_field, fact_type, key in fact_mappings:
            value = extraction.get(ext_field)
            if value:
                confidence = self.calculate_fact_confidence(
                    value=value,
                    source_quality=source_quality,
                    extraction_method='llm',
                    has_quote=False
                )
                
                fact = self.ExtractedFact(
                    fact_type=fact_type,
                    key=key,
                    value=value,
                    source_url=extraction.get('source_url', ''),
                    source_domain=extraction.get('source_domain', ''),
                    extraction_method='llm',
                    confidence=confidence
                )
                self._current_session.add_fact(fact)
    
    async def research_market(
        self,
        sector: str,
        sub_sector: str = "",
        focus: str = "M&A investment analysis"
    ) -> Tuple[Dict, float]:
        """
        Research market intelligence for a sector.
        
        Returns:
            (market_data, confidence_score)
        """
        
        print(f"\n📈 MARKET INTELLIGENCE: {sector}")
        print("=" * 55)
        
        queries = [
            f"{sector} market size India 2024 2025",
            f"{sector} industry growth CAGR forecast",
            f"{sector} {sub_sector} market trends analysis" if sub_sector else f"{sector} industry trends",
            f"{sector} M&A deals acquisitions India",
            f"{sector} competitive landscape market leaders",
            f"{sector} industry challenges opportunities",
        ]
        
        all_results = []
        for query in queries[:5]:
            results = await self.search_multiple_sources(query, 5)
            all_results.extend(results)
        
        # Dedupe and fetch
        seen = set()
        unique = [r for r in all_results if r.get('url') not in seen and not seen.add(r.get('url', ''))]
        
        print(f"  Found {len(unique)} market intelligence sources")
        
        market_data = {}
        extractions = []
        
        for result in unique[:12]:
            try:
                extracted = await self.fetch_and_extract(result.get('url', ''), sector, sector)
                if extracted:
                    market_ext = await self.extract_with_janus(
                        extracted['raw_content'],
                        sector,
                        sector,
                        "market"
                    )
                    if market_ext:
                        extractions.append(market_ext)
            except:
                continue
        
        # Merge market data
        if extractions:
            for ext in extractions:
                for key, val in ext.items():
                    if val and key not in ['extraction_confidence']:
                        if key not in market_data:
                            market_data[key] = val
                        elif isinstance(val, list) and isinstance(market_data[key], list):
                            market_data[key].extend(val)
        
        confidence = min(1.0, len(extractions) * 0.15 + 0.2)
        
        print(f"  📊 Market Intelligence Confidence: {confidence:.0%}")
        
        return market_data, confidence


# ============================================================================
# INTEGRATION FUNCTIONS
# ============================================================================

async def enhanced_company_research(
    company_name: str,
    sector: str = "",
    depth: str = "thorough"
) -> Dict:
    """High-level function for enhanced company research"""
    
    researcher = EnhancedJanusResearcher()
    
    try:
        data, confidence, sources = await researcher.research_company(
            company_name, sector, depth
        )
        
        return {
            "company_name": company_name,
            "sector": sector,
            "data": data,
            "confidence": confidence,
            "sources": sources,
            "research_depth": depth
        }
    finally:
        await researcher.close()


async def enhanced_market_research(
    sector: str,
    sub_sector: str = ""
) -> Dict:
    """High-level function for enhanced market research"""
    
    researcher = EnhancedJanusResearcher()
    
    try:
        data, confidence = await researcher.research_market(sector, sub_sector)
        
        return {
            "sector": sector,
            "sub_sector": sub_sector,
            "market_data": data,
            "confidence": confidence
        }
    finally:
        await researcher.close()


# ============================================================================
# TEST
# ============================================================================

if __name__ == "__main__":
    async def test():
        print("=" * 60)
        print("ENHANCED JANUS RESEARCHER TEST")
        print("=" * 60)
        
        result = await enhanced_company_research(
            "Infosys Limited",
            sector="Technology",
            depth="standard"
        )
        
        print("\n" + "=" * 60)
        print("FINAL RESULTS")
        print("=" * 60)
        print(f"Company: {result['company_name']}")
        print(f"Confidence: {result['confidence']:.0%}")
        print(f"Sources: {len(result['sources'])}")
        print(f"\nData Keys: {list(result['data'].keys())}")
        
        if result['data'].get('description'):
            desc = result['data']['description']
            if isinstance(desc, list):
                desc = desc[0]
            print(f"\nDescription: {str(desc)[:200]}...")
    
    asyncio.run(test())
