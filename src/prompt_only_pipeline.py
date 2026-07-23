"""
Prompt-Only Pipeline with Market Intelligence
=============================================

Generates M&A investment teasers using ONLY a prompt (company name/description).
No private data files required - relies entirely on deep web research.

This module integrates:
1. Problem Statement Understanding (M&A teaser requirements)
2. Deep Web Research (company public data, news, financials)
3. Market Intelligence (sector trends, comparable companies)
4. AI-Powered Content Generation (Janus)
5. Smart Prompt Recommendations (aligned with investment banking needs)

Author: Kelp M&A Team
"""

import asyncio
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import OUTPUT_DIR

# Import core components
try:
    from src.vision.janus_engine import get_janus_engine, JanusProEngine
    HAS_JANUS = True
except ImportError:
    HAS_JANUS = False

try:
    from src.content_generation.advanced_research_engine import AdvancedResearchEngine
    HAS_RESEARCH = True
except ImportError:
    HAS_RESEARCH = False

try:
    from src.image_intelligence.ai_image_pipeline import fetch_ai_driven_images
    HAS_AI_IMAGES = True
except ImportError:
    HAS_AI_IMAGES = False


# =============================================================================
# PROBLEM STATEMENT KNOWLEDGE BASE
# =============================================================================

# M&A Teaser Requirements from Problem Statement
MA_TEASER_REQUIREMENTS = {
    "slide_structure": {
        "slide1": {
            "title": "Business Profile & Infrastructure",
            "focus": ["company overview", "products/services", "market presence", "geographic footprint"],
            "key_elements": ["anonymized description", "product segments", "end-user industries", "certifications"]
        },
        "slide2": {
            "title": "Financial & Operational Performance",
            "focus": ["revenue metrics", "growth rates", "profitability", "unit economics"],
            "key_elements": ["CAGR", "EBITDA margins", "revenue mix charts", "key KPIs"]
        },
        "slide3": {
            "title": "Investment Highlights",
            "focus": ["investment thesis", "competitive moats", "growth opportunities"],
            "key_elements": ["3-4 compelling hooks", "market opportunity", "strategic value"]
        }
    },
    "evaluation_criteria": {
        "editable_ppt": {"weight": 30, "requirements": "Native charts, proper branding, editable format"},
        "adaptability": {"weight": 25, "requirements": "Sector-specific templates, relevant metrics"},
        "data_fusion": {"weight": 20, "requirements": "Public + private data coherently blended"},
        "anonymization": {"weight": 15, "requirements": "Professional, unidentifiable yet compelling"},
        "citation": {"weight": 10, "requirements": "Every claim traceable to source"}
    }
}

# Sector-Specific Investment Focus Areas (from Problem Statement)
SECTOR_INVESTMENT_FOCUS = {
    "Manufacturing": {
        "slide1_focus": ["manufacturing footprint", "product segments", "certifications", "production capacity"],
        "slide2_metrics": ["Revenue CAGR (15%+)", "EBITDA margins (20%+)", "capacity utilization", "export %"],
        "slide3_hooks": ["proprietary portfolio", "entry barriers", "logistics advantages", "consolidation play"],
        "key_kpis": ["production capacity (tonnes/year)", "customer retention %", "certification count"],
        "comparable_metrics": ["EV/EBITDA", "EV/Revenue", "gross margin %"]
    },
    "D2C": {
        "slide1_focus": ["brand overview", "channel presence", "product portfolio", "target demographic"],
        "slide2_metrics": ["Revenue CAGR (65%+)", "LTV/CAC (>7x)", "repeat rate (35%+)", "gross margin (70%+)"],
        "slide3_hooks": ["top-ranked positioning", "profitability", "market whitespace", "founder strength"],
        "key_kpis": ["CAC", "LTV", "AOV", "monthly active customers", "NPS"],
        "comparable_metrics": ["revenue multiple", "GMV growth", "contribution margin"]
    },
    "Pharma": {
        "slide1_focus": ["research pipeline", "regulatory status", "patent portfolio", "therapeutic areas"],
        "slide2_metrics": ["R&D efficiency", "approval success rate", "revenue by product", "patent timeline"],
        "slide3_hooks": ["patent moat", "unmet medical need", "regulatory advantages", "exclusivity window"],
        "key_kpis": ["pipeline count by stage", "approved products", "patent years remaining"],
        "comparable_metrics": ["EV/R&D", "price/pipeline value", "revenue per approved drug"]
    },
    "Technology": {
        "slide1_focus": ["product value prop", "user base", "TAM", "competitive differentiation"],
        "slide2_metrics": ["ARR growth", "retention rate", "unit economics", "gross margin"],
        "slide3_hooks": ["product-market fit", "TAM capture", "network effects", "switching costs"],
        "key_kpis": ["MRR", "NRR", "CAC payback", "magic number", "NPS"],
        "comparable_metrics": ["EV/ARR", "revenue multiple", "Rule of 40 score"]
    },
    "Logistics": {
        "slide1_focus": ["network coverage", "infrastructure", "fleet size", "geographic presence"],
        "slide2_metrics": ["throughput growth", "cost per delivery", "utilization rate", "on-time %"],
        "slide3_hooks": ["capital efficiency", "consolidation play", "essential infrastructure"],
        "key_kpis": ["delivery cost", "network cities", "capacity", "automation level"],
        "comparable_metrics": ["EV/shipment", "EV/EBITDA", "asset turnover"]
    },
    "Entertainment": {
        "slide1_focus": ["venue portfolio", "geographic presence", "technology", "brand positioning"],
        "slide2_metrics": ["revenue per seat", "occupancy rate", "F&B contribution", "advertising revenue"],
        "slide3_hooks": ["premium positioning", "expansion potential", "technology advantage"],
        "key_kpis": ["screens count", "average ticket price", "concession revenue %"],
        "comparable_metrics": ["EV/screen", "EV/EBITDA", "revenue per seat"]
    }
}

# Investment Banking Prompt Categories
IB_PROMPT_CATEGORIES = {
    "financial_analysis": {
        "description": "Deep dive into financial performance and metrics",
        "prompt_templates": [
            "Analyze the revenue growth trajectory and profitability trends",
            "Evaluate unit economics and path to profitability",
            "Assess working capital efficiency and cash flow generation",
            "Compare financial metrics against sector benchmarks"
        ],
        "relevance": ["slide2", "slide3"]
    },
    "competitive_positioning": {
        "description": "Market position and competitive advantages",
        "prompt_templates": [
            "Identify key competitive moats and barriers to entry",
            "Analyze market share and positioning vs. competitors",
            "Evaluate brand strength and customer loyalty metrics",
            "Assess pricing power and margin sustainability"
        ],
        "relevance": ["slide1", "slide3"]
    },
    "growth_opportunities": {
        "description": "Future growth drivers and expansion potential",
        "prompt_templates": [
            "Identify untapped market segments and expansion opportunities",
            "Analyze international expansion potential",
            "Evaluate new product/service adjacencies",
            "Assess M&A consolidation opportunities in the sector"
        ],
        "relevance": ["slide3"]
    },
    "operational_efficiency": {
        "description": "Operational metrics and scalability",
        "prompt_templates": [
            "Analyze operational leverage and scalability",
            "Evaluate supply chain efficiency and costs",
            "Assess technology investments and digital transformation",
            "Review workforce productivity and automation"
        ],
        "relevance": ["slide2"]
    },
    "risk_assessment": {
        "description": "Risk factors and mitigation strategies",
        "prompt_templates": [
            "Identify key regulatory and compliance risks",
            "Assess customer concentration and dependency risks",
            "Evaluate macroeconomic sensitivity",
            "Analyze technology and disruption risks"
        ],
        "relevance": ["slide3"]
    },
    "deal_rationale": {
        "description": "Investment thesis and deal attractiveness",
        "prompt_templates": [
            "Articulate the core investment thesis",
            "Identify strategic buyer synergies",
            "Evaluate PE/VC investment attractiveness",
            "Assess optimal deal structure and timing"
        ],
        "relevance": ["slide3"]
    }
}


@dataclass
class PromptOnlyContext:
    """Context gathered from prompt-only research"""
    company_name: str
    sector: str = ""
    sub_sector: str = ""
    company_description: str = ""
    products_services: List[str] = field(default_factory=list)
    key_metrics: Dict[str, Any] = field(default_factory=dict)
    recent_news: List[str] = field(default_factory=list)
    market_trends: List[str] = field(default_factory=list)
    competitors: List[str] = field(default_factory=list)
    web_sources: List[str] = field(default_factory=list)
    confidence_score: float = 0.0


@dataclass
class SmartRecommendation:
    """AI-generated prompt recommendation"""
    prompt: str
    category: str
    relevance_score: float
    rationale: str
    slide_impact: List[str]
    market_context: str = ""


# Try importing enhanced researcher
try:
    from src.research.enhanced_janus_researcher import EnhancedJanusResearcher, enhanced_company_research
    HAS_ENHANCED_RESEARCH = True
except ImportError:
    HAS_ENHANCED_RESEARCH = False


class PromptOnlyPipeline:
    """
    Generates M&A teasers using only a prompt (company name/description).
    No private data files required.
    
    Now uses EnhancedJanusResearcher for higher accuracy and confidence.
    """
    
    def __init__(self):
        self.janus = get_janus_engine() if HAS_JANUS else None
        self.research_engine = AdvancedResearchEngine() if HAS_RESEARCH else None
        self.enhanced_researcher = EnhancedJanusResearcher() if HAS_ENHANCED_RESEARCH else None
        
        print("  🔮 Prompt-Only Pipeline initialized")
        if self.janus:
            print("  ✓ Janus AI available for intelligent research")
        if self.enhanced_researcher:
            print("  ✓ Enhanced Janus Researcher available (HIGH ACCURACY)")
        elif self.research_engine:
            print("  ✓ Standard Research Engine available")
    
    async def close(self):
        """Clean up resources"""
        if self.enhanced_researcher:
            try:
                await self.enhanced_researcher.close()
            except:
                pass
        if self.research_engine:
            try:
                await self.research_engine.close()
            except:
                pass
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def research_company(
        self, 
        prompt: str,
        depth: str = "thorough"
    ) -> PromptOnlyContext:
        """
        Research a company using only the prompt.
        
        NOW USES ENHANCED JANUS RESEARCHER for higher accuracy.
        
        Args:
            prompt: Company name or description (e.g., "Gati Limited logistics company")
            depth: Research depth - 'quick', 'standard', 'thorough', 'exhaustive'
            
        Returns:
            PromptOnlyContext with all gathered information
        """
        print(f"\n🔍 RESEARCHING: {prompt}")
        print("=" * 50)
        
        context = PromptOnlyContext(company_name=prompt)
        
        # Step 1: Use Janus to extract company name and initial classification
        if self.janus and self.janus.is_available():
            print("  🧠 AI analyzing prompt...")
            
            extract_prompt = f"""Analyze this company reference and extract key information.
            
Input: "{prompt}"

Return a JSON object with:
{{
    "company_name": "extracted or inferred company name (clean, official name)",
    "likely_sector": "one of: Manufacturing, D2C, Pharma, Technology, Logistics, Entertainment, Financial Services, Other",
    "sub_sector": "specific sub-sector if identifiable",
    "country": "primary country of operation if identifiable"
}}

Return ONLY the JSON, no explanation."""

            try:
                response = self.janus.generate_text(extract_prompt, temperature=0.2, max_tokens=300)
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    extracted = json.loads(json_match.group())
                    context.company_name = extracted.get('company_name', prompt)
                    context.sector = extracted.get('likely_sector', '')
                    context.sub_sector = extracted.get('sub_sector', '')
                    print(f"    ✓ Company: {context.company_name}")
                    print(f"    ✓ Sector: {context.sector}")
            except Exception as e:
                print(f"    ⚠ Initial extraction error: {e}")
        
        # Step 2: Use Enhanced Janus Researcher (PRIMARY METHOD)
        if self.enhanced_researcher:
            print("  🔬 Using Enhanced Janus Researcher (HIGH ACCURACY)...")
            
            try:
                data, confidence, sources = await self.enhanced_researcher.research_company(
                    context.company_name,
                    context.sector,
                    depth
                )
                
                # Map enhanced data to context
                context = self._map_enhanced_data_to_context(context, data, sources, confidence)
                
                print(f"  ✓ Enhanced research complete: {confidence:.0%} confidence")
                
            except Exception as e:
                print(f"    ⚠ Enhanced researcher error: {e}")
                # Fall back to standard research
                context = await self._fallback_research(context, depth)
        else:
            # Use standard research if enhanced not available
            context = await self._fallback_research(context, depth)
        
        # Step 3: Fill gaps with Janus knowledge if needed
        if context.confidence_score < 0.5 and self.janus:
            print("    🧠 Enhancing with AI knowledge base...")
            context = await self._fill_from_ai_knowledge(context)
        
        # Step 4: Final confidence calculation
        context.confidence_score = self._calculate_confidence(context)
        print(f"\n  📊 Final Research Confidence: {context.confidence_score:.0%}")
        
        return context
    
    def _map_enhanced_data_to_context(
        self, 
        context: PromptOnlyContext, 
        data: Dict, 
        sources: List[str],
        confidence: float
    ) -> PromptOnlyContext:
        """Map enhanced researcher data to PromptOnlyContext"""
        
        print(f"    📥 Mapping enhanced data (keys: {list(data.keys())[:10]})")
        
        # Description - check multiple possible locations
        desc = (
            data.get('description') or 
            data.get('company_description') or 
            data.get('merged_data', {}).get('company_description') or
            data.get('merged_data', {}).get('description')
        )
        if desc:
            if isinstance(desc, list):
                # Join multiple descriptions
                context.company_description = ". ".join(str(d) for d in desc if d)[:1000]
            else:
                context.company_description = str(desc)[:1000]
            print(f"      ✓ Description: {len(context.company_description)} chars")
        
        # Products - check multiple possible locations
        products = (
            data.get('products') or 
            data.get('products_services') or 
            data.get('merged_data', {}).get('products_services') or
            data.get('merged_data', {}).get('products')
        )
        if products:
            flat_products = []
            if isinstance(products, list):
                for p in products:
                    if isinstance(p, list):
                        flat_products.extend(str(x) for x in p if x)
                    elif p and str(p).lower() not in ['null', 'none', 'n/a', '']:
                        flat_products.append(str(p))
            context.products_services = list(set(flat_products))[:10]
            print(f"      ✓ Products: {len(context.products_services)} items")
        
        # Key metrics - check multiple possible locations
        metrics = (
            data.get('metrics') or 
            data.get('key_metrics') or 
            data.get('merged_data', {}).get('key_metrics') or
            data.get('merged_data', {}).get('metrics')
        )
        if metrics:
            merged_metrics = {}
            if isinstance(metrics, list):
                for m in metrics:
                    if isinstance(m, dict):
                        for k, v in m.items():
                            if v and str(v).lower() not in ['null', 'none', 'n/a', '']:
                                merged_metrics[k] = v
            elif isinstance(metrics, dict):
                for k, v in metrics.items():
                    if v and str(v).lower() not in ['null', 'none', 'n/a', '']:
                        merged_metrics[k] = v
            context.key_metrics = merged_metrics
            print(f"      ✓ Metrics: {len(context.key_metrics)} fields")
        
        # Geography - check multiple possible locations
        geo = (
            data.get('geography') or 
            data.get('geographic_presence') or 
            data.get('merged_data', {}).get('geographic_presence') or
            data.get('merged_data', {}).get('geography')
        )
        if geo and isinstance(geo, list):
            valid_geo = [g for g in geo if g and str(g).lower() not in ['null', 'none']]
            if valid_geo:
                context.geographic_distribution = {loc: 100//len(valid_geo) for loc in valid_geo[:5]}
                print(f"      ✓ Geography: {len(context.geographic_distribution)} regions")
        
        # Recent news - check multiple possible locations
        news = (
            data.get('news') or 
            data.get('recent_news') or 
            data.get('merged_data', {}).get('recent_news') or
            data.get('merged_data', {}).get('news')
        )
        if news and isinstance(news, list):
            valid_news = [str(n)[:200] for n in news if n and str(n).lower() not in ['null', 'none']]
            context.recent_news = valid_news[:5]
            print(f"      ✓ News: {len(context.recent_news)} items")
        
        # Competitors - check multiple possible locations
        competitors = (
            data.get('competitors') or 
            data.get('merged_data', {}).get('competitors')
        )
        if competitors and isinstance(competitors, list):
            valid_competitors = [str(c) for c in competitors if c and str(c).lower() not in ['null', 'none']]
            context.competitors = valid_competitors[:5]
            print(f"      ✓ Competitors: {len(context.competitors)} entries")
        
        # Market trends
        trends = (
            data.get('market_trends') or 
            data.get('merged_data', {}).get('market_trends')
        )
        if trends and isinstance(trends, list):
            context.market_trends = [str(t) for t in trends if t][:5]
        
        # Sources
        context.web_sources = sources if sources else []
        print(f"      ✓ Sources: {len(context.web_sources)} validated")
        
        # Set initial confidence from enhanced researcher
        context.confidence_score = confidence
        
        return context
    
    async def _fallback_research(
        self, 
        context: PromptOnlyContext, 
        depth: str
    ) -> PromptOnlyContext:
        """Fallback to standard research methods"""
        
        print("  🌐 Using standard research methods...")
        
        depth_config = {
            "quick": 5,
            "standard": 10,
            "thorough": 15,
            "exhaustive": 25
        }
        max_sources = depth_config.get(depth, 10)
        
        all_content = []
        search_queries = [
            f"{context.company_name} company overview business",
            f"{context.company_name} revenue financial performance",
            f"{context.company_name} products services",
        ]
        
        # Try using AdvancedResearchEngine
        if self.research_engine:
            try:
                for query in search_queries[:3]:
                    print(f"    🔎 Searching: {query[:40]}...")
                    
                    search_results = await self.research_engine.search_duckduckgo(
                        query, 
                        num_results=max_sources // 3
                    )
                    
                    for result in search_results:
                        url = result.get('url', '')
                        if url:
                            try:
                                web_source = await self.research_engine.fetch_webpage_content(url)
                                if web_source:
                                    all_content.append({
                                        'url': url,
                                        'title': web_source.title,
                                        'content': web_source.content[:2000]
                                    })
                                    context.web_sources.append(url)
                                    print(f"      ✓ Fetched: {web_source.title[:40]}...")
                            except:
                                all_content.append({
                                    'url': url,
                                    'title': result.get('title', ''),
                                    'content': result.get('snippet', '')
                                })
                                
            except Exception as e:
                print(f"    ⚠ Research engine error: {e}")
        
        # Extract with Janus if we have content
        if all_content and self.janus:
            print(f"    📊 Analyzing {len(all_content)} sources with AI...")
            combined_content = "\n\n---\n\n".join([
                f"SOURCE: {r.get('title', 'Unknown')}\nCONTENT: {r.get('content', '')[:1500]}"
                for r in all_content[:5]
            ])
            context = await self._extract_company_info(context, combined_content)
        
        return context
    
    async def _fill_from_ai_knowledge(self, context: PromptOnlyContext) -> PromptOnlyContext:
        """Use Janus AI knowledge to fill missing company information"""
        
        knowledge_prompt = f"""Based on your knowledge about {context.company_name} in the {context.sector or 'business'} sector, provide:

1. Company description (2-3 sentences suitable for investment teaser)
2. Main products/services (list 3-5)
3. Key business metrics if known (revenue, growth, market position)
4. Recent developments or notable achievements

Format as JSON:
{{
    "company_description": "professional description",
    "products_services": ["list", "of", "products"],
    "key_metrics": {{"metric": "value"}},
    "recent_news": ["notable developments"]
}}

If uncertain about specific facts, indicate "estimated" or use ranges. Return ONLY JSON."""

        try:
            response = self.janus.generate_text(knowledge_prompt, temperature=0.3, max_tokens=600)
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                
                if not context.company_description:
                    context.company_description = data.get('company_description', '')
                if not context.products_services:
                    context.products_services = data.get('products_services', [])
                if not context.key_metrics:
                    context.key_metrics = data.get('key_metrics', {})
                if not context.recent_news:
                    context.recent_news = data.get('recent_news', [])
                    
                context.web_sources.append("AI Knowledge Base (Janus)")
                    
        except Exception as e:
            print(f"      ⚠ AI knowledge fill error: {e}")
        
        return context
    
    async def _search_and_read(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search web and read relevant content using multiple methods"""
        results = []
        
        # Method 1: Try duckduckgo_search
        try:
            from duckduckgo_search import DDGS
            
            with DDGS() as ddgs:
                search_results = list(ddgs.text(query, max_results=max_results * 2))
                
                for result in search_results[:max_results]:
                    results.append({
                        'url': result.get('href', ''),
                        'title': result.get('title', ''),
                        'content': result.get('body', '')
                    })
                    
            if results:
                return results
                    
        except Exception as e:
            print(f"      ⚠ DuckDuckGo search failed: {e}")
        
        # Method 2: Try using requests directly with a search API
        try:
            import requests
            import urllib.parse
            
            # Try using searx instance or direct search
            search_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(search_url, headers=headers, timeout=10)
            if response.status_code == 200:
                # Parse HTML for results (basic extraction)
                import re
                links = re.findall(r'href="(https?://[^"]+)"[^>]*>([^<]+)</a>', response.text)
                for url, title in links[:max_results]:
                    if 'duckduckgo' not in url and len(title) > 10:
                        results.append({
                            'url': url,
                            'title': title,
                            'content': f"Result for: {query}"
                        })
                
                if results:
                    return results
                    
        except Exception as e:
            print(f"      ⚠ Direct search failed: {e}")
        
        # Method 3: Fallback - generate content using Janus based on general knowledge
        if self.janus and self.janus.is_available():
            try:
                knowledge_prompt = f"""Based on your knowledge, provide factual information about:
{query}

Include: company overview, main products/services, key business areas, notable facts.
Keep response concise and factual. If unsure, say 'limited data available'."""

                response = self.janus.generate_text(knowledge_prompt, temperature=0.3, max_tokens=500)
                if response and 'limited data' not in response.lower():
                    results.append({
                        'url': 'AI Knowledge Base',
                        'title': f"AI Research: {query}",
                        'content': response
                    })
                    
            except Exception as e:
                print(f"      ⚠ AI knowledge fallback failed: {e}")
        
        return results
    
    async def _extract_company_info(
        self, 
        context: PromptOnlyContext, 
        web_content: str
    ) -> PromptOnlyContext:
        """Extract structured company information from web content using AI"""
        
        if not self.janus:
            return context
        
        extract_prompt = f"""Extract company information from this web research content for M&A teaser preparation.

COMPANY: {context.company_name}
SECTOR: {context.sector}

WEB CONTENT:
{web_content[:4000]}

Extract and return a JSON object:
{{
    "company_description": "2-3 sentence professional description suitable for investment teaser",
    "products_services": ["list of main products/services"],
    "key_metrics": {{
        "revenue": "if found",
        "growth_rate": "if found", 
        "employee_count": "if found",
        "market_share": "if found",
        "key_stats": ["other important numbers"]
    }},
    "recent_news": ["recent developments, max 3"],
    "competitors": ["main competitors if mentioned"],
    "market_trends": ["relevant industry trends"]
}}

Return ONLY the JSON."""

        try:
            response = self.janus.generate_text(extract_prompt, temperature=0.3, max_tokens=800)
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                context.company_description = data.get('company_description', '')
                context.products_services = data.get('products_services', [])
                context.key_metrics = data.get('key_metrics', {})
                context.recent_news = data.get('recent_news', [])
                context.competitors = data.get('competitors', [])
                context.market_trends = data.get('market_trends', [])
        except Exception as e:
            print(f"      ⚠ Extraction error: {e}")
        
        return context
    
    def _calculate_confidence(self, context: PromptOnlyContext) -> float:
        """
        Calculate confidence score based on gathered information.
        
        Enhanced scoring with weighted factors for M&A teaser quality.
        """
        score = 0.0
        weights = {
            'description': 0.20,      # Critical for slide 1
            'sector': 0.10,           # Important for targeting
            'products': 0.15,         # Key for business understanding
            'metrics': 0.25,          # Critical for slide 2 (financials)
            'news': 0.10,             # Helpful for slide 3 (investment hooks)
            'sources': 0.15,          # Data reliability
            'competitors': 0.05,      # Market context
        }
        
        # Description quality
        if context.company_description:
            desc_len = len(context.company_description)
            if desc_len > 200:
                score += weights['description']
            elif desc_len > 100:
                score += weights['description'] * 0.7
            elif desc_len > 50:
                score += weights['description'] * 0.4
        
        # Sector identification
        if context.sector and context.sector != 'Other':
            score += weights['sector']
        elif context.sector:
            score += weights['sector'] * 0.5
        
        # Products/services coverage
        if context.products_services:
            product_count = len(context.products_services)
            if product_count >= 5:
                score += weights['products']
            elif product_count >= 3:
                score += weights['products'] * 0.7
            elif product_count >= 1:
                score += weights['products'] * 0.4
        
        # Key metrics (most important for M&A)
        if context.key_metrics:
            filled_metrics = sum(1 for v in context.key_metrics.values() 
                                if v and str(v).lower() not in ['null', 'none', 'n/a', ''])
            if filled_metrics >= 5:
                score += weights['metrics']
            elif filled_metrics >= 3:
                score += weights['metrics'] * 0.7
            elif filled_metrics >= 1:
                score += weights['metrics'] * 0.4
        
        # Recent news
        if context.recent_news:
            news_count = len(context.recent_news)
            if news_count >= 3:
                score += weights['news']
            elif news_count >= 1:
                score += weights['news'] * 0.5
        
        # Source reliability
        if context.web_sources:
            source_count = len(context.web_sources)
            if source_count >= 5:
                score += weights['sources']
            elif source_count >= 3:
                score += weights['sources'] * 0.7
            elif source_count >= 1:
                score += weights['sources'] * 0.4
        
        # Competitors
        if context.competitors and len(context.competitors) >= 1:
            score += weights['competitors']
        
        return min(1.0, score)
    
    async def generate_smart_recommendations(
        self,
        context: PromptOnlyContext = None,
        sector: str = None,
        current_prompt: str = None,
        include_market_intel: bool = True
    ) -> List[SmartRecommendation]:
        """
        Generate intelligent prompt recommendations aligned with:
        - M&A teaser problem statement requirements
        - Sector-specific investment focus areas
        - Current market trends and news
        
        Args:
            context: Research context if available
            sector: Company sector
            current_prompt: User's current prompt for context
            include_market_intel: Whether to fetch current market intelligence
            
        Returns:
            List of SmartRecommendation objects
        """
        recommendations = []
        
        # Determine sector
        if context and context.sector:
            sector = context.sector
        elif not sector:
            sector = "Manufacturing"  # Default
        
        # Get sector-specific focus areas from problem statement
        sector_focus = SECTOR_INVESTMENT_FOCUS.get(
            sector, 
            SECTOR_INVESTMENT_FOCUS.get("Manufacturing")
        )
        
        # Fetch current market intelligence
        market_intel = ""
        if include_market_intel and self.research_engine:
            try:
                market_intel = await self._get_market_intelligence(sector)
            except:
                pass
        
        # Generate recommendations using AI
        if self.janus and self.janus.is_available():
            recommendations = await self._generate_ai_recommendations(
                context, sector, sector_focus, market_intel, current_prompt
            )
        
        # Add problem-statement-aligned recommendations
        recommendations.extend(self._get_problem_statement_recommendations(sector, sector_focus))
        
        # Sort by relevance and deduplicate
        seen_prompts = set()
        unique_recs = []
        for rec in sorted(recommendations, key=lambda x: x.relevance_score, reverse=True):
            prompt_key = rec.prompt.lower()[:50]
            if prompt_key not in seen_prompts:
                seen_prompts.add(prompt_key)
                unique_recs.append(rec)
        
        return unique_recs[:8]  # Return top 8
    
    async def _get_market_intelligence(self, sector: str) -> str:
        """Fetch current market intelligence for the sector"""
        
        queries = [
            f"{sector} industry trends 2024 2025 India",
            f"{sector} M&A deals acquisitions recent",
            f"{sector} market growth forecast India"
        ]
        
        intel_parts = []
        
        try:
            from duckduckgo_search import DDGS
            
            with DDGS() as ddgs:
                for query in queries[:2]:
                    results = list(ddgs.news(query, max_results=3))
                    for r in results:
                        intel_parts.append(f"- {r.get('title', '')}: {r.get('body', '')[:200]}")
        except:
            pass
        
        return "\n".join(intel_parts[:5])
    
    async def _generate_ai_recommendations(
        self,
        context: PromptOnlyContext,
        sector: str,
        sector_focus: Dict,
        market_intel: str,
        current_prompt: str
    ) -> List[SmartRecommendation]:
        """Use AI to generate contextual recommendations"""
        
        recommendations = []
        
        context_info = ""
        if context:
            context_info = f"""
COMPANY CONTEXT:
- Name: {context.company_name}
- Description: {context.company_description[:300] if context.company_description else 'Unknown'}
- Products: {', '.join(context.products_services[:5]) if context.products_services else 'Unknown'}
- Recent News: {'; '.join(context.recent_news[:2]) if context.recent_news else 'None found'}
"""
        
        prompt = f"""Generate 5 investment analysis prompts for an M&A teaser presentation.

SECTOR: {sector}
{context_info}

SECTOR-SPECIFIC FOCUS (from M&A teaser requirements):
- Slide 2 Metrics: {', '.join(sector_focus.get('slide2_metrics', [])[:3])}
- Slide 3 Hooks: {', '.join(sector_focus.get('slide3_hooks', [])[:3])}
- Key KPIs: {', '.join(sector_focus.get('key_kpis', [])[:3])}

CURRENT MARKET INTELLIGENCE:
{market_intel[:500] if market_intel else 'Not available'}

USER'S CURRENT FOCUS: {current_prompt if current_prompt else 'None specified'}

Generate prompts that:
1. Help extract data for the M&A teaser slides
2. Are specific to this sector's investment criteria
3. Connect to current market trends
4. Are actionable and focused

Return JSON array:
[
    {{
        "prompt": "specific analysis prompt",
        "category": "one of: financial_analysis, competitive_positioning, growth_opportunities, operational_efficiency, deal_rationale",
        "rationale": "why this prompt is valuable for the teaser",
        "slide_impact": ["slide1", "slide2", "slide3"],
        "market_connection": "how this connects to current market trends"
    }}
]

Return ONLY the JSON array."""

        try:
            response = self.janus.generate_text(prompt, temperature=0.5, max_tokens=1000)
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                recs_data = json.loads(json_match.group())
                for rec in recs_data:
                    recommendations.append(SmartRecommendation(
                        prompt=rec.get('prompt', ''),
                        category=rec.get('category', 'financial_analysis'),
                        relevance_score=0.85,
                        rationale=rec.get('rationale', ''),
                        slide_impact=rec.get('slide_impact', ['slide2']),
                        market_context=rec.get('market_connection', '')
                    ))
        except Exception as e:
            print(f"      ⚠ AI recommendation error: {e}")
        
        return recommendations
    
    def _get_problem_statement_recommendations(
        self, 
        sector: str, 
        sector_focus: Dict
    ) -> List[SmartRecommendation]:
        """Generate recommendations directly from problem statement requirements"""
        
        recommendations = []
        
        # Financial Analysis prompts (for Slide 2)
        for metric in sector_focus.get('slide2_metrics', [])[:2]:
            recommendations.append(SmartRecommendation(
                prompt=f"Analyze {metric.lower()} performance and trajectory",
                category="financial_analysis",
                relevance_score=0.9,
                rationale=f"Key metric for {sector} sector slide 2 as per M&A teaser requirements",
                slide_impact=["slide2"],
                market_context=f"Critical for {sector} sector valuation"
            ))
        
        # Investment Hooks prompts (for Slide 3)
        for hook in sector_focus.get('slide3_hooks', [])[:2]:
            recommendations.append(SmartRecommendation(
                prompt=f"Evaluate {hook.lower()} as investment thesis",
                category="deal_rationale",
                relevance_score=0.85,
                rationale=f"Investment hook for {sector} sector slide 3",
                slide_impact=["slide3"],
                market_context="Key differentiator for investor pitch"
            ))
        
        # Competitive positioning (for Slide 1 & 3)
        recommendations.append(SmartRecommendation(
            prompt=f"Analyze market position and competitive advantages in {sector}",
            category="competitive_positioning",
            relevance_score=0.8,
            rationale="Essential for business overview and investment thesis",
            slide_impact=["slide1", "slide3"],
            market_context="Differentiates company in crowded market"
        ))
        
        # Growth opportunities
        recommendations.append(SmartRecommendation(
            prompt=f"Identify expansion opportunities and market whitespace",
            category="growth_opportunities",
            relevance_score=0.75,
            rationale="Demonstrates upside potential for investors",
            slide_impact=["slide3"],
            market_context="Critical for growth-focused investors"
        ))
        
        return recommendations
    
    def build_synthetic_document(self, context: PromptOnlyContext) -> str:
        """
        Build a synthetic document from researched data.
        This can be fed into the existing pipeline.
        """
        
        sections = []
        
        # Company Overview
        sections.append(f"## Company Overview\n{context.company_description}")
        
        # Products and Services
        if context.products_services:
            sections.append(f"## Products and Services\n" + 
                          "\n".join([f"- {p}" for p in context.products_services]))
        
        # Key Metrics
        if context.key_metrics:
            metrics_text = []
            for k, v in context.key_metrics.items():
                if v and str(v).strip():
                    metrics_text.append(f"- {k}: {v}")
            if metrics_text:
                sections.append(f"## Key Metrics\n" + "\n".join(metrics_text))
        
        # Recent News
        if context.recent_news:
            sections.append(f"## Recent Developments\n" + 
                          "\n".join([f"- {n}" for n in context.recent_news]))
        
        # Market Trends
        if context.market_trends:
            sections.append(f"## Market Trends\n" + 
                          "\n".join([f"- {t}" for t in context.market_trends]))
        
        # Competitors
        if context.competitors:
            sections.append(f"## Competitive Landscape\n" + 
                          f"Key competitors: {', '.join(context.competitors)}")
        
        # Sources
        if context.web_sources:
            sections.append(f"## Sources\n" + 
                          "\n".join([f"- {s}" for s in context.web_sources[:10]]))
        
        return "\n\n".join(sections)


class MarketIntelligenceEngine:
    """
    Provides real-time market intelligence for prompt recommendations
    and content generation.
    """
    
    def __init__(self):
        self.janus = get_janus_engine() if HAS_JANUS else None
        self.cache = {}
    
    async def get_sector_intelligence(self, sector: str) -> Dict:
        """Get comprehensive sector intelligence"""
        
        cache_key = f"{sector}_{datetime.now().strftime('%Y%m%d')}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        intel = {
            "sector": sector,
            "market_size": None,
            "growth_rate": None,
            "key_trends": [],
            "recent_deals": [],
            "valuation_multiples": {},
            "key_players": [],
            "risks": [],
            "opportunities": []
        }
        
        try:
            from duckduckgo_search import DDGS
            
            with DDGS() as ddgs:
                # Market trends
                trends = list(ddgs.text(f"{sector} industry trends 2024 2025", max_results=5))
                intel["key_trends"] = [t.get('title', '') for t in trends[:3]]
                
                # Recent M&A
                deals = list(ddgs.news(f"{sector} M&A acquisition deal", max_results=5))
                intel["recent_deals"] = [d.get('title', '') for d in deals[:3]]
                
                # Market size
                size_results = list(ddgs.text(f"{sector} market size India billion", max_results=3))
                if size_results:
                    # Extract market size from results
                    for r in size_results:
                        body = r.get('body', '')
                        size_match = re.search(r'\$?\s*(\d+(?:\.\d+)?)\s*(?:billion|bn|B)', body, re.IGNORECASE)
                        if size_match:
                            intel["market_size"] = f"${size_match.group(1)} billion"
                            break
                        
        except Exception as e:
            print(f"  ⚠ Market intelligence error: {e}")
        
        self.cache[cache_key] = intel
        return intel
    
    async def get_comparable_transactions(self, sector: str, limit: int = 5) -> List[Dict]:
        """Get recent comparable M&A transactions"""
        
        transactions = []
        
        try:
            from duckduckgo_search import DDGS
            
            with DDGS() as ddgs:
                results = list(ddgs.news(
                    f"{sector} acquisition deal valuation India",
                    max_results=limit * 2
                ))
                
                for r in results[:limit]:
                    transactions.append({
                        "title": r.get('title', ''),
                        "source": r.get('source', ''),
                        "date": r.get('date', ''),
                        "summary": r.get('body', '')[:200]
                    })
                    
        except:
            pass
        
        return transactions


# =============================================================================
# API INTEGRATION
# =============================================================================

async def generate_prompt_only_teaser(
    prompt: str,
    custom_analysis: str = None,
    research_depth: str = "thorough"
) -> Dict:
    """
    Main entry point: Generate M&A teaser using only a prompt.
    
    Args:
        prompt: Company name or description
        custom_analysis: Optional specific analysis focus
        research_depth: 'quick', 'standard', 'thorough', 'exhaustive'
        
    Returns:
        Dict with teaser data ready for PPT generation
    """
    pipeline = PromptOnlyPipeline()
    
    # Research the company
    context = await pipeline.research_company(prompt, depth=research_depth)
    
    # Build synthetic document
    synthetic_doc = pipeline.build_synthetic_document(context)
    
    return {
        "company_name": context.company_name,
        "sector": context.sector,
        "sub_sector": context.sub_sector,
        "confidence": context.confidence_score,
        "synthetic_document": synthetic_doc,
        "context": context,
        "sources": context.web_sources
    }


async def get_smart_recommendations(
    sector: str = None,
    company_context: str = None,
    current_prompt: str = None
) -> List[Dict]:
    """
    Get AI-powered prompt recommendations.
    
    Returns list of recommendation dicts with:
    - prompt: The suggested prompt
    - category: Type of analysis
    - rationale: Why this is valuable
    - slide_impact: Which slides benefit
    - market_context: Current market relevance
    """
    pipeline = PromptOnlyPipeline()
    
    context = None
    if company_context:
        context = PromptOnlyContext(company_name=company_context)
        context.sector = sector or ""
    
    recommendations = await pipeline.generate_smart_recommendations(
        context=context,
        sector=sector,
        current_prompt=current_prompt,
        include_market_intel=True
    )
    
    return [
        {
            "prompt": rec.prompt,
            "category": rec.category,
            "relevance_score": rec.relevance_score,
            "rationale": rec.rationale,
            "slide_impact": rec.slide_impact,
            "market_context": rec.market_context
        }
        for rec in recommendations
    ]


# =============================================================================
# TEST
# =============================================================================

if __name__ == "__main__":
    async def test():
        print("=" * 60)
        print("PROMPT-ONLY PIPELINE TEST")
        print("=" * 60)
        
        # Test 1: Research a company
        pipeline = PromptOnlyPipeline()
        
        print("\n📋 Test 1: Research Company")
        context = await pipeline.research_company(
            "Tata Consultancy Services technology company",
            depth="quick"
        )
        print(f"Company: {context.company_name}")
        print(f"Sector: {context.sector}")
        print(f"Confidence: {context.confidence_score:.0%}")
        
        # Test 2: Get recommendations
        print("\n📋 Test 2: Smart Recommendations")
        recommendations = await pipeline.generate_smart_recommendations(
            context=context,
            include_market_intel=True
        )
        print(f"\nTop recommendations for {context.sector}:")
        for i, rec in enumerate(recommendations[:5], 1):
            print(f"\n{i}. {rec.prompt}")
            print(f"   Category: {rec.category}")
            print(f"   Rationale: {rec.rationale[:80]}...")
            print(f"   Slides: {', '.join(rec.slide_impact)}")
        
        # Test 3: Build synthetic document
        print("\n📋 Test 3: Synthetic Document")
        doc = pipeline.build_synthetic_document(context)
        print(f"Document length: {len(doc)} chars")
        print(f"Preview:\n{doc[:500]}...")
    
    asyncio.run(test())
