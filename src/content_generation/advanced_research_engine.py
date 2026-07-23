"""
Advanced Research Engine - Gemini-Style Web Research
=====================================================

Implements deep web research with:
1. Multi-source search (DuckDuckGo via ddgs package)
2. Actual webpage content fetching and extraction
3. LLM-powered summarization with source citations
4. Statistics extraction and validation
5. Market intelligence aggregation

This replicates Gemini's ability to search, read, and synthesize web content.
"""

import re
import json
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from urllib.parse import quote_plus, urlparse
from bs4 import BeautifulSoup
import time

# Import new ddgs package for DuckDuckGo search
try:
    from ddgs import DDGS
    HAS_DDGS = True
except ImportError:
    HAS_DDGS = False
    print("⚠ ddgs package not installed. Run: pip install ddgs")


@dataclass
class WebSource:
    """A single web source with extracted content"""
    url: str
    title: str
    domain: str
    content: str  # Full extracted text
    snippet: str  # Brief summary
    statistics: List[str] = field(default_factory=list)
    relevance_score: float = 0.0
    fetch_time: float = 0.0


@dataclass
class MarketIntelligence:
    """Comprehensive market intelligence from web research"""
    # Market sizing
    market_size: str = ""
    market_size_year: str = ""
    market_cagr: str = ""
    tam_sam_som: Dict[str, str] = field(default_factory=dict)
    
    # Competitive landscape
    key_players: List[str] = field(default_factory=list)
    market_shares: Dict[str, str] = field(default_factory=dict)
    
    # Industry trends
    trends: List[str] = field(default_factory=list)
    growth_drivers: List[str] = field(default_factory=list)
    challenges: List[str] = field(default_factory=list)
    
    # Financial benchmarks
    industry_margins: Dict[str, str] = field(default_factory=dict)
    valuation_multiples: Dict[str, str] = field(default_factory=dict)
    
    # Raw statistics extracted
    statistics: Dict[str, str] = field(default_factory=dict)
    
    # Sources for citation
    sources: List[str] = field(default_factory=list)
    
    # LLM-generated insights
    executive_summary: str = ""
    investment_implications: List[str] = field(default_factory=list)


class AdvancedResearchEngine:
    """
    Gemini-style web research engine using Janus Pro 7B.
    
    REAL WEB SEARCH VERSION with:
    - Aggressive parallel web fetching (20+ concurrent connections)
    - Connection pooling with keep-alive
    - OPTIONAL caching (disabled by default for fresh data)
    - Reduced rate limiting for speed
    - Semaphore-controlled concurrency
    
    Key capabilities:
    1. Search multiple sources with smart query generation
    2. Fetch and parse actual webpage content
    3. Extract statistics, facts, and figures
    4. Janus Pro 7B-powered synthesis and summarization
    5. Source attribution and citation
    """
    
    # Class-level cache for web content - CLEARED ON EACH NEW RESEARCH
    _web_cache: Dict[str, str] = {}
    _cache_lock = asyncio.Lock() if asyncio.get_event_loop().is_running() else None
    
    def __init__(self, max_concurrent: int = 25, force_refresh: bool = True):
        # Lazy-load Janus
        self._janus_engine = None
        self.session: Optional[aiohttp.ClientSession] = None
        
        # FORCE REFRESH: Clear cache for real web searches
        self.force_refresh = force_refresh
        if force_refresh:
            AdvancedResearchEngine._web_cache.clear()
            print("  🌐 WEB RESEARCH: Cache cleared - will fetch FRESH data from web")
        
        # OPTIMIZATION: Higher concurrency limits
        self.max_concurrent = max_concurrent
        self._semaphore = None  # Created lazily
        
        # Request headers to avoid blocking
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # OPTIMIZATION: Reduced rate limiting (0.1s instead of 0.5s)
        self._last_request_time = 0
        self._min_request_interval = 0.1  # Faster fetching
        
        # Stats tracking
        self._fetch_count = 0
        self._cache_hits = 0
    
    @property
    def janus_engine(self):
        """Lazy load Janus engine"""
        if self._janus_engine is None:
            from src.vision.janus_engine import get_janus_engine
            self._janus_engine = get_janus_engine()
        return self._janus_engine
    
    def _get_semaphore(self) -> asyncio.Semaphore:
        """Get or create semaphore for concurrent limiting"""
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.max_concurrent)
        return self._semaphore
        
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session with optimized pooling"""
        if self.session is None or self.session.closed:
            # OPTIMIZATION: Increased limits and faster timeouts
            timeout = aiohttp.ClientTimeout(total=20, connect=5, sock_read=15)
            connector = aiohttp.TCPConnector(
                limit=50,  # Total connections (up from 10)
                limit_per_host=10,  # Per-host limit (up from 3)
                keepalive_timeout=30,
                enable_cleanup_closed=True,
                force_close=False,
            )
            self.session = aiohttp.ClientSession(
                timeout=timeout, 
                connector=connector,
                headers=self.headers
            )
        return self.session
    
    async def close(self):
        """Close the HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def _rate_limit(self):
        """Minimal rate limiting for speed"""
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < self._min_request_interval:
            await asyncio.sleep(self._min_request_interval - elapsed)
        self._last_request_time = time.time()
    
    # =========================================================================
    # SEARCH FUNCTIONALITY
    # =========================================================================
    
    async def search_duckduckgo(self, query: str, num_results: int = 10) -> List[Dict]:
        """Search DuckDuckGo using the ddgs package - REAL WEB SEARCH with UNIQUENESS"""
        await self._rate_limit()
        results = []
        
        if not HAS_DDGS:
            print("  ⚠ ddgs package not available")
            return results
        
        # UNIQUENESS: Add variation to query for fresh results every run
        import random
        variation_tokens = ["latest", "recent", "current", "2024", "2025", "2026", "detailed", "comprehensive"]
        variation = random.choice(variation_tokens)
        year = datetime.now().year
        varied_query = f"{query} {variation}" if random.random() > 0.5 else f"{variation} {query}"
        
        try:
            print(f"    🔎 LIVE WEB SEARCH: '{varied_query[:50]}...'")
            # Use the ddgs package - runs synchronously but wrapped in async
            ddgs_results = list(DDGS().text(varied_query, max_results=num_results))
            
            for r in ddgs_results:
                url = r.get('href', '')
                title = r.get('title', '')
                snippet = r.get('body', '')
                
                if url and title:
                    results.append({
                        'url': url,
                        'title': title,
                        'snippet': snippet,
                        'domain': urlparse(url).netloc
                    })
            
            if results:
                print(f"      ✓ Found {len(results)} results from web")
                    
        except Exception as e:
            print(f"  ⚠ Search error: {e}")
        
        return results
    
    async def fetch_webpage_content(self, url: str, max_chars: int = 15000) -> Optional[WebSource]:
        """
        Fetch and extract readable content from a webpage - LIVE WEB FETCH.
        
        REAL WEB VERSION with:
        - Cache bypassed when force_refresh=True
        - Semaphore-controlled concurrency
        - Faster timeout handling
        """
        # Check cache first - ONLY if not force_refresh
        cache_key = url
        if not self.force_refresh and cache_key in AdvancedResearchEngine._web_cache:
            self._cache_hits += 1
            cached = AdvancedResearchEngine._web_cache[cache_key]
            if cached:
                print(f"      📁 Using cached: {urlparse(url).netloc}")
                return cached
            return None
        
        self._fetch_count += 1
        start_time = time.time()
        print(f"      🌐 LIVE FETCH: {urlparse(url).netloc}")
        
        # Use semaphore to control concurrency
        async with self._get_semaphore():
            try:
                session = await self._get_session()
                
                async with session.get(url, allow_redirects=True) as resp:
                    if resp.status != 200:
                        AdvancedResearchEngine._web_cache[cache_key] = None
                        return None
                    
                    content_type = resp.headers.get('content-type', '')
                    if 'text/html' not in content_type and 'text/plain' not in content_type:
                        AdvancedResearchEngine._web_cache[cache_key] = None
                        return None
                    
                    html = await resp.text()
                    soup = BeautifulSoup(html, 'lxml')  # Use lxml for speed
                    
                    # Remove unwanted elements (faster batch removal)
                    for tag in soup(['script', 'style', 'nav', 'footer', 'header', 
                                    'aside', 'iframe', 'noscript', 'form', 'svg', 'img']):
                        tag.decompose()
                    
                    # Get title
                    title = ""
                    title_tag = soup.find('title')
                    if title_tag:
                        title = title_tag.get_text(strip=True)
                    
                    # Extract main content (optimized selector order)
                    main_content = None
                    for selector in ['article', 'main', '#content', '.content', 
                                    '.post-content', '.article-body']:
                        main_content = soup.select_one(selector)
                        if main_content:
                            break
                    
                    if not main_content:
                        main_content = soup.find('body')
                    
                    if not main_content:
                        AdvancedResearchEngine._web_cache[cache_key] = None
                        return None
                    
                    # Get text content (optimized)
                    text = main_content.get_text(separator=' ', strip=True)
                    text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
                    text = text[:max_chars]
                    
                    # Extract statistics from the content
                    statistics = self._extract_statistics(text)
                    
                    fetch_time = time.time() - start_time
                    
                    source = WebSource(
                        url=url,
                        title=title,
                        domain=urlparse(url).netloc,
                        content=text,
                        snippet=text[:300] + "..." if len(text) > 300 else text,
                        statistics=statistics,
                        fetch_time=fetch_time
                    )
                    
                    # Cache the result
                    AdvancedResearchEngine._web_cache[cache_key] = source
                    return source
                    
            except asyncio.TimeoutError:
                AdvancedResearchEngine._web_cache[cache_key] = None
            except Exception as e:
                AdvancedResearchEngine._web_cache[cache_key] = None
        
        return None
    
    def _extract_statistics(self, text: str) -> List[str]:
        """Extract meaningful statistics from text"""
        stats = []
        
        patterns = [
            # Market size patterns
            (r'(?:market\s+size|market\s+valued|worth|estimated)\s*(?:at|of)?\s*'
             r'[\$₹]?\s*[\d,.]+\s*(?:billion|million|trillion|crore|Bn|B|M|Cr)', 'market_size'),
            
            # CAGR patterns
            (r'CAGR\s*(?:of)?\s*[\d.]+\s*%', 'cagr'),
            (r'(?:growing|growth)\s*(?:at|of)?\s*[\d.]+\s*%\s*(?:CAGR|annually)?', 'growth'),
            
            # Revenue/financial
            (r'(?:revenue|sales|turnover)\s*(?:of|at|reached)?\s*[\$₹]?\s*[\d,.]+\s*'
             r'(?:billion|million|crore|Cr|B|M)', 'revenue'),
            
            # Margin patterns
            (r'(?:EBITDA|operating|profit|net)\s*margin\s*(?:of|at)?\s*[\d.]+\s*%', 'margin'),
            
            # Market share
            (r'(?:market\s+share|share)\s*(?:of|at)?\s*[\d.]+\s*%', 'share'),
            
            # Year projections
            (r'(?:by|in|reach)\s*(?:20\d{2})\s*[\$₹]?\s*[\d,.]+\s*'
             r'(?:billion|million|trillion|crore)', 'projection'),
            
            # Employee/scale
            (r'[\d,]+\s*(?:employees|workforce|staff|professionals)', 'scale'),
            
            # Percentage changes
            (r'(?:increased|grew|rose|declined)\s*(?:by)?\s*[\d.]+\s*%', 'change'),
        ]
        
        for pattern, stat_type in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches[:3]:  # Limit per type
                stats.append(match.strip())
        
        return list(set(stats))[:15]  # Dedupe and limit
    
    # =========================================================================
    # LLM INTEGRATION FOR ANALYSIS
    # =========================================================================
    
    async def _call_llm(self, prompt: str, max_tokens: int = 1500, 
                        temperature: float = 0.3) -> str:
        """Call Janus Pro 7B with optimized parameters for factual extraction"""
        try:
            result = self.janus_engine.generate_text(prompt, temperature=temperature, max_tokens=max_tokens)
            return result if result else ""
        except Exception as e:
            print(f"  ⚠ Janus LLM call error: {e}")
        
        return ""
    
    async def synthesize_research(self, sources: List[WebSource], 
                                   sector: str, custom_prompt: str = None,
                                   focus_areas: List[str] = None) -> Dict[str, Any]:
        """
        Gemini-style synthesis: Read all sources and generate insights.
        
        NOW ENHANCED WITH:
        - custom_prompt: When provided, synthesis focuses on answering this specific query
        - focus_areas: Prioritizes extraction of data related to these areas
        """
        if not sources:
            return {}
        
        # Combine content from all sources (increased depth)
        combined_content = "\n\n---\n\n".join([
            f"SOURCE: {s.domain}\nTITLE: {s.title}\nCONTENT:\n{s.content[:4000]}"
            for s in sources[:7]  # Increased from 5 to 7 sources
        ])
        
        # Build focus instruction based on custom prompt
        focus_instruction = ""
        if custom_prompt:
            focus_instruction = f"""
CRITICAL FOCUS: The user has a specific analysis query:
"{custom_prompt}"

Your PRIMARY task is to find and extract data that directly answers or relates to this query.
ALL extracted insights should be filtered through this lens. Prioritize information relevant to the query."""
        
        if focus_areas:
            areas_str = ", ".join(focus_areas)
            focus_instruction += f"""
PRIORITY AREAS: Focus especially on: {areas_str}"""
        
        prompt = f"""You are a senior M&A research analyst synthesizing web research for an investment teaser.

SECTOR: {sector}
{focus_instruction}

WEB RESEARCH SOURCES:
{combined_content}

TASK: Extract and synthesize KEY INVESTMENT-RELEVANT DATA from these sources.
{f"Focus on data that answers: {custom_prompt}" if custom_prompt else "Perform EXHAUSTIVE extraction of all relevant data."}

OUTPUT FORMAT (JSON):
{{
    "market_size": "exact figure with currency and year, e.g., '$45 Billion (2024)'",
    "market_cagr": "percentage with period, e.g., '12.5% CAGR (2024-2030)'",
    "key_trends": ["trend 1 with specific data", "trend 2 with numbers", "trend 3", "trend 4"],
    "growth_drivers": ["driver 1 with quantification", "driver 2", "driver 3", "driver 4"],
    "key_statistics": {{
        "stat_name": "stat_value with source"
    }},
    "competitive_landscape": "detailed overview with market share data if available",
    "investment_implications": ["implication 1 for investors", "implication 2", "implication 3"],
    {'"prompt_focused_insights": "key findings specifically answering the user query",' if custom_prompt else ""}
    "data_confidence": "high/medium/low based on source quality"
}}

RULES:
1. ONLY include data that appears in the sources - do not fabricate
2. Include SPECIFIC NUMBERS wherever available (%, $, ₹, etc.)
3. Cite approximate source (e.g., "per industry reports")
4. If data is not available, use null instead of making up values
5. Focus on India market data when available
6. {f"PRIORITIZE data relevant to: {custom_prompt}" if custom_prompt else "Extract ALL available metrics comprehensively"}
7. For exhaustive mining, leave no relevant statistic unextracted

OUTPUT JSON:"""

        response = await self._call_llm(prompt, max_tokens=1200, temperature=0.2)
        
        try:
            # Extract JSON from response
            json_match = re.search(r'\{[\s\S]+\}', response)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        
        return {}
    
    # =========================================================================
    # COMPREHENSIVE RESEARCH PIPELINE
    # =========================================================================
    
    async def deep_research(self, sector: str, sub_sector: str = "",
                            company_context: str = "", custom_prompt: str = None,
                            max_sources: int = None, focus_areas: List[str] = None) -> MarketIntelligence:
        """
        Perform comprehensive Gemini-style research - NO STATIC LIMITS.
        
        NOW ENHANCED WITH DYNAMIC SCALING:
        - custom_prompt: When provided, ALL research centers on this specific query
        - max_sources: DYNAMIC - calculated from context complexity (no cap)
        - focus_areas: Specific areas to prioritize in research
        
        Modes:
        1. PROMPT-FOCUSED: When custom_prompt is provided, generates targeted search queries
           around the user's specific question/analysis focus
        2. EXHAUSTIVE MINING: When no prompt, performs broad comprehensive research
        
        Steps:
        1. Generate smart search queries (prompt-focused or broad)
        2. Search and rank results - NO LIMIT on sources
        3. Fetch actual page content - scales with availability
        4. Extract statistics
        5. LLM synthesis (with prompt context)
        6. Return structured intelligence
        """
        intel = MarketIntelligence()
        focus_areas = focus_areas or []
        
        # DYNAMIC max_sources calculation - NO STATIC CAP
        if max_sources is None:
            # Calculate based on sector complexity and prompt
            sector_words = len(sector.split()) + len(sub_sector.split())
            prompt_complexity = len(custom_prompt.split()) // 5 if custom_prompt else 3
            max_sources = max(15, sector_words * 5 + prompt_complexity * 3)  # Scales infinitely
        
        # Determine analysis mode
        if custom_prompt:
            print(f"  🎯 PROMPT-FOCUSED ANALYSIS: '{custom_prompt[:80]}...'")
            print(f"  📊 DYNAMIC SOURCE LIMIT: {max_sources} (scales with prompt complexity)")
            # Generate queries specifically around the custom prompt
            queries = self._generate_prompt_focused_queries(custom_prompt, sector, sub_sector)
        else:
            print(f"  🔍 EXHAUSTIVE MINING MODE: {sector} (UNLIMITED depth)")
            print(f"  📊 DYNAMIC SOURCE LIMIT: {max_sources} (scales with sector)")
            # Generate broad comprehensive queries
            queries = self._generate_exhaustive_queries(sector, sub_sector, focus_areas)
        
        # Collect all search results - DYNAMIC QUERY LIMIT
        all_results = []
        query_limit = len(queries)  # NO LIMIT - use all generated queries
        
        for query in queries[:query_limit]:
            results = await self.search_duckduckgo(query, max_sources)  # Full depth per query
            all_results.extend(results)
        
        # Deduplicate by URL
        seen_urls = set()
        unique_results = []
        for r in all_results:
            if r['url'] not in seen_urls:
                seen_urls.add(r['url'])
                unique_results.append(r)
        
        print(f"  📄 Found {len(unique_results)} unique sources")
        
        # Fetch actual page content - NO STATIC LIMIT, process ALL unique results
        fetch_limit = len(unique_results)  # DYNAMIC: fetch ALL available sources
        fetch_tasks = [
            self.fetch_webpage_content(r['url']) 
            for r in unique_results[:fetch_limit]
        ]
        
        fetched_sources = await asyncio.gather(*fetch_tasks, return_exceptions=True)
        
        # Filter successful fetches
        valid_sources = [
            s for s in fetched_sources 
            if isinstance(s, WebSource) and s.content
        ]
        
        print(f"  📖 Successfully read {len(valid_sources)} pages")
        
        # Extract statistics from snippets (fallback)
        for result in unique_results:
            snippet = result.get('snippet', '')
            # Ensure snippet is a string (defensive handling)
            if isinstance(snippet, dict):
                snippet = str(snippet.get('text', '')) or str(snippet)
            elif not isinstance(snippet, str):
                snippet = str(snippet) if snippet else ''
            
            stats = self._extract_statistics(snippet)
            for stat in stats:
                if 'market' in stat.lower() and not intel.market_size:
                    intel.market_size = stat
                elif 'cagr' in stat.lower() and not intel.market_cagr:
                    intel.market_cagr = stat
        
        # Extract from fetched content
        for source in valid_sources:
            intel.sources.append(f"{source.domain}: {source.title[:50]}")
            
            for stat in source.statistics:
                stat_lower = stat.lower()
                if 'market' in stat_lower and 'size' in source.content.lower()[:500]:
                    if not intel.market_size or len(stat) > len(intel.market_size):
                        intel.market_size = stat
                elif 'cagr' in stat_lower:
                    if not intel.market_cagr:
                        intel.market_cagr = stat
                elif 'margin' in stat_lower:
                    intel.industry_margins['benchmark'] = stat
        
        # LLM Synthesis for deeper insights (NOW WITH PROMPT CONTEXT)
        if valid_sources:
            synthesis = await self.synthesize_research(
                valid_sources, sector, 
                custom_prompt=custom_prompt,  # Pass prompt for focused synthesis
                focus_areas=focus_areas
            )
            
            if synthesis:
                if synthesis.get('market_size') and synthesis['market_size'] != 'null':
                    intel.market_size = synthesis['market_size']
                if synthesis.get('market_cagr') and synthesis['market_cagr'] != 'null':
                    intel.market_cagr = synthesis['market_cagr']
                if synthesis.get('key_trends'):
                    intel.trends = [t for t in synthesis['key_trends'] if t][:4]
                if synthesis.get('growth_drivers'):
                    intel.growth_drivers = [d for d in synthesis['growth_drivers'] if d][:4]
                if synthesis.get('key_statistics'):
                    intel.statistics.update(synthesis['key_statistics'])
                if synthesis.get('investment_implications'):
                    intel.investment_implications = synthesis['investment_implications'][:3]
                if synthesis.get('competitive_landscape'):
                    # Extract company names from competitive landscape
                    comp_text = synthesis['competitive_landscape']
                    # Simple pattern to find capitalized company names
                    companies = re.findall(r'\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\b', comp_text)
                    intel.key_players = [c for c in companies if len(c) > 3][:5]
                
                # NEW: Store prompt-specific insights if available
                if synthesis.get('prompt_focused_insights'):
                    intel.statistics['prompt_analysis'] = synthesis['prompt_focused_insights']
        
        # Generate executive summary (prompt-aware)
        if intel.market_size or intel.market_cagr or intel.trends:
            intel.executive_summary = await self._generate_executive_summary(
                intel, sector, custom_prompt=custom_prompt
            )
        
        print(f"  ✓ Research complete: Market={intel.market_size or 'N/A'}, "
              f"CAGR={intel.market_cagr or 'N/A'}, "
              f"{len(intel.trends)} trends, {len(intel.statistics)} stats")
        
        return intel
    
    def _generate_prompt_focused_queries(self, custom_prompt: str, sector: str, 
                                          sub_sector: str) -> List[str]:
        """Generate search queries specifically tailored to the user's custom prompt"""
        # Extract key terms from the prompt
        prompt_lower = custom_prompt.lower()
        
        queries = [
            f"{sector} {custom_prompt}",  # Direct prompt search
            f"{custom_prompt} India market analysis",
            f"{sector} {sub_sector} {custom_prompt}",
        ]
        
        # Add specific query types based on prompt content
        if any(word in prompt_lower for word in ['growth', 'expand', 'increase', 'revenue']):
            queries.append(f"{sector} growth drivers {custom_prompt} 2024 2025")
            queries.append(f"{sector} revenue expansion strategies")
        
        if any(word in prompt_lower for word in ['risk', 'challenge', 'threat', 'problem']):
            queries.append(f"{sector} industry challenges risks 2024")
            queries.append(f"{sector} market threats analysis")
        
        if any(word in prompt_lower for word in ['competitor', 'competition', 'market share', 'player']):
            queries.append(f"{sector} top companies market share India")
            queries.append(f"{sector} competitive landscape analysis")
        
        if any(word in prompt_lower for word in ['valuation', 'investment', 'deal', 'acquisition', 'm&a']):
            queries.append(f"{sector} valuation multiples 2024")
            queries.append(f"{sector} M&A deals acquisitions India")
        
        if any(word in prompt_lower for word in ['technology', 'innovation', 'digital', 'ai']):
            queries.append(f"{sector} technology trends innovation 2024")
            queries.append(f"{sector} digital transformation")
        
        if any(word in prompt_lower for word in ['margin', 'profit', 'ebitda', 'cost']):
            queries.append(f"{sector} industry margins profitability benchmark")
            queries.append(f"{sector} cost structure analysis")
        
        return queries[:8]  # Limit to 8 focused queries
    
    def _generate_exhaustive_queries(self, sector: str, sub_sector: str, 
                                      focus_areas: List[str]) -> List[str]:
        """Generate comprehensive broad queries for exhaustive mining"""
        queries = [
            # Market fundamentals
            f"{sector} India market size 2024 2025 billion",
            f"{sector} industry CAGR growth rate forecast 2030",
            f"{sector} {sub_sector} market trends analysis",
            
            # Competition and players
            f"{sector} India top companies market share ranking",
            f"{sector} competitive landscape industry leaders",
            
            # Investment angle
            f"{sector} industry outlook investment opportunities",
            f"{sector} M&A activity deals acquisitions 2024",
            f"{sector} valuations multiples PE VC",
            
            # Trends and drivers
            f"{sector} industry trends 2024 2025 forecast",
            f"{sector} growth drivers demand factors",
            f"{sector} challenges risks headwinds",
            
            # Financial benchmarks
            f"{sector} industry margins EBITDA profitability",
            f"{sector} revenue growth benchmark companies",
            
            # Sub-sector specific
            f"{sub_sector} market size growth India",
            f"{sub_sector} industry analysis report",
        ]
        
        # Add queries based on focus areas
        for area in focus_areas:
            area_lower = area.lower()
            if 'financial' in area_lower:
                queries.append(f"{sector} financial performance metrics benchmark")
            elif 'growth' in area_lower:
                queries.append(f"{sector} growth opportunities expansion plans")
            elif 'market' in area_lower:
                queries.append(f"{sector} market position competitive analysis")
            elif 'risk' in area_lower:
                queries.append(f"{sector} risk factors industry challenges")
        
        return queries
    
    async def _generate_executive_summary(self, intel: MarketIntelligence, 
                                          sector: str, custom_prompt: str = None) -> str:
        """Generate a concise executive summary of market intelligence"""
        
        data_points = []
        if intel.market_size:
            data_points.append(f"Market size: {intel.market_size}")
        if intel.market_cagr:
            data_points.append(f"Growth: {intel.market_cagr}")
        if intel.trends:
            data_points.append(f"Key trends: {', '.join(intel.trends[:2])}")
        
        if not data_points:
            return ""
        
        prompt = f"""Write a 2-sentence executive summary for investors about the {sector} market.

DATA:
{chr(10).join(data_points)}

Write in professional investment banking style. Include specific numbers.
SUMMARY:"""

        return await self._call_llm(prompt, max_tokens=150, temperature=0.3)


# Convenience function for pipeline integration
async def perform_deep_research(sector: str, sub_sector: str = "", 
                                company_context: str = "") -> MarketIntelligence:
    """Perform deep web research and return market intelligence"""
    engine = AdvancedResearchEngine()
    try:
        return await engine.deep_research(sector, sub_sector, company_context)
    finally:
        await engine.close()
