"""
Data Fusion Engine - Deep Integration of Private & Public Data
==============================================================

This engine creates a COHERENT BRIDGE between:
1. PRIVATE DATA: Uploaded company files (financials, reports, internal docs)
2. PUBLIC DATA: Live market intelligence from web scraping, news, stocks

The fusion creates a unified "Company Intelligence Profile" that powers
PPT generation with REAL, DEEPLY PROCESSED data - not simulations.

Philosophy:
-----------
Like the fusion of two elements in alchemy, private and public data
combine to reveal insights neither could provide alone. Private data
shows WHAT the company IS; public data shows WHERE it STANDS in the
market cosmos. Together, they paint the complete investment picture.
"""

import asyncio
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
import hashlib

# Import market intelligence
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from src.market_intelligence.real_market_engine import RealMarketIntelligenceEngine as RealMarketEngine
    HAS_MARKET_ENGINE = True
except ImportError:
    HAS_MARKET_ENGINE = False
    print("⚠ Market engine not available")


@dataclass
class PrivateDataProfile:
    """Profile extracted from private/uploaded company data"""
    company_name: str = ""
    sector: str = ""
    sub_sector: str = ""
    
    # Financial metrics from private files
    revenue: Optional[float] = None
    revenue_growth: Optional[float] = None
    ebitda: Optional[float] = None
    ebitda_margin: Optional[float] = None
    net_profit: Optional[float] = None
    
    # Operational data
    products_services: List[str] = field(default_factory=list)
    clients: List[str] = field(default_factory=list)
    geographic_presence: List[str] = field(default_factory=list)
    employee_count: Optional[int] = None
    certifications: List[str] = field(default_factory=list)
    
    # Qualitative insights
    business_description: str = ""
    competitive_advantages: List[str] = field(default_factory=list)
    investment_highlights: List[str] = field(default_factory=list)
    
    # Source tracking
    source_files: List[str] = field(default_factory=list)
    extraction_timestamp: str = ""
    confidence_score: float = 0.0


@dataclass
class PublicDataProfile:
    """Profile aggregated from public/market intelligence sources"""
    sector: str = ""
    
    # Market metrics (from live web scraping)
    market_size: str = ""
    market_cagr: str = ""
    sector_multiples: str = ""  # EV/EBITDA range
    
    # Live market data
    deal_activity: Dict[str, Any] = field(default_factory=dict)
    sector_news: List[Dict[str, str]] = field(default_factory=list)
    stock_performance: List[Dict[str, Any]] = field(default_factory=list)
    
    # Industry insights
    industry_trends: List[str] = field(default_factory=list)
    growth_drivers: List[str] = field(default_factory=list)
    key_players: List[str] = field(default_factory=list)
    
    # Market sentiment
    sentiment_score: float = 0.0  # -1 to 1 (bearish to bullish)
    sentiment_label: str = "Neutral"
    
    # Source tracking
    news_sources: List[str] = field(default_factory=list)
    data_freshness: str = ""  # How recent the data is
    api_sources: List[str] = field(default_factory=list)


@dataclass 
class FusedIntelligenceProfile:
    """
    THE UNIFIED PROFILE - Fusion of Private + Public Data
    
    This is the "philosopher's stone" of our data alchemy -
    transforming raw inputs into golden investment insights.
    """
    # Identity
    codename: str = ""
    sector: str = ""
    sub_sector: str = ""
    
    # Private layer (from uploaded files)
    private_data: PrivateDataProfile = field(default_factory=PrivateDataProfile)
    
    # Public layer (from market intel)
    public_data: PublicDataProfile = field(default_factory=PublicDataProfile)
    
    # Fused insights (computed from both)
    valuation_context: str = ""  # How company metrics compare to market
    competitive_position: str = ""  # Where company stands in market
    market_opportunity: str = ""  # Growth potential based on market data
    
    # Investment thesis (AI-generated from fusion)
    investment_highlights: List[str] = field(default_factory=list)
    risk_factors: List[str] = field(default_factory=list)
    key_metrics_vs_market: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Fusion metadata
    fusion_timestamp: str = ""
    fusion_confidence: float = 0.0
    data_completeness: Dict[str, float] = field(default_factory=dict)  # % of fields filled
    
    # Pipeline tracking (for visualization)
    pipeline_stages: List[Dict[str, Any]] = field(default_factory=list)


class DataFusionEngine:
    """
    The Data Fusion Engine - Where Private Meets Public
    
    This engine orchestrates the deep integration of:
    1. Private company data (uploaded files)
    2. Public market intelligence (live from Market Intel tab)
    
    It creates a coherent narrative that powers PPT generation
    with REAL, contextual insights.
    """
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.market_engine = RealMarketEngine() if HAS_MARKET_ENGINE else None
        self.fusion_cache: Dict[str, FusedIntelligenceProfile] = {}
        
    def log(self, message: str, level: str = "INFO"):
        """Log with visual indicators"""
        if self.verbose:
            symbols = {
                "INFO": "ℹ️", "SUCCESS": "✅", "FUSION": "🔮",
                "PRIVATE": "🔒", "PUBLIC": "🌐", "MERGE": "⚗️",
                "INSIGHT": "💡", "WARN": "⚠️", "ERROR": "❌"
            }
            print(f"  {symbols.get(level, '•')} {message}")
    
    async def create_fusion_profile(
        self,
        private_extraction: Dict[str, Any],
        sector: str,
        company_name: str = "",
        include_market_intel: bool = True
    ) -> FusedIntelligenceProfile:
        """
        Create a unified intelligence profile by fusing private and public data.
        
        This is the core operation - the alchemical transformation where
        raw data becomes investment gold.
        """
        fusion = FusedIntelligenceProfile()
        fusion.fusion_timestamp = datetime.now().isoformat()
        
        # Track pipeline stages for visualization
        stages = []
        
        # ═══════════════════════════════════════════════════════════
        # STAGE 1: PRIVATE DATA INGESTION
        # ═══════════════════════════════════════════════════════════
        self.log("Stage 1: Ingesting private data...", "PRIVATE")
        stage1_start = datetime.now()
        
        private_profile = self._extract_private_profile(private_extraction, sector, company_name)
        fusion.private_data = private_profile
        fusion.sector = private_profile.sector or sector
        fusion.sub_sector = private_profile.sub_sector
        
        stages.append({
            "stage": "private_ingestion",
            "name": "Private Data Ingestion",
            "status": "completed",
            "duration_ms": (datetime.now() - stage1_start).total_seconds() * 1000,
            "data_points": self._count_data_points(private_profile),
            "icon": "🔒",
            "description": f"Extracted {self._count_data_points(private_profile)} data points from uploaded files"
        })
        
        self.log(f"Extracted {self._count_data_points(private_profile)} private data points", "SUCCESS")
        
        # ═══════════════════════════════════════════════════════════
        # STAGE 2: PUBLIC DATA AGGREGATION (Market Intel)
        # ═══════════════════════════════════════════════════════════
        if include_market_intel and self.market_engine:
            self.log("Stage 2: Aggregating public market intelligence...", "PUBLIC")
            stage2_start = datetime.now()
            
            try:
                public_profile = await self._aggregate_public_data(fusion.sector)
                fusion.public_data = public_profile
                
                stages.append({
                    "stage": "public_aggregation",
                    "name": "Public Data Aggregation",
                    "status": "completed",
                    "duration_ms": (datetime.now() - stage2_start).total_seconds() * 1000,
                    "data_points": self._count_public_data_points(public_profile),
                    "icon": "🌐",
                    "description": f"Aggregated {len(public_profile.sector_news)} news articles, {len(public_profile.stock_performance)} stocks"
                })
                
                self.log(f"Aggregated public data: {len(public_profile.sector_news)} news, {len(public_profile.stock_performance)} stocks", "SUCCESS")
                
            except Exception as e:
                self.log(f"Public data aggregation failed: {e}", "WARN")
                stages.append({
                    "stage": "public_aggregation",
                    "name": "Public Data Aggregation",
                    "status": "partial",
                    "duration_ms": (datetime.now() - stage2_start).total_seconds() * 1000,
                    "error": str(e),
                    "icon": "🌐",
                    "description": "Partial data retrieved"
                })
        else:
            stages.append({
                "stage": "public_aggregation",
                "name": "Public Data Aggregation",
                "status": "skipped",
                "icon": "🌐",
                "description": "Market intel integration not requested"
            })
        
        # ═══════════════════════════════════════════════════════════
        # STAGE 3: DATA FUSION (The Alchemy)
        # ═══════════════════════════════════════════════════════════
        self.log("Stage 3: Fusing private + public data...", "FUSION")
        stage3_start = datetime.now()
        
        # Generate fused insights
        fusion = self._perform_fusion(fusion)
        
        stages.append({
            "stage": "data_fusion",
            "name": "Data Fusion",
            "status": "completed",
            "duration_ms": (datetime.now() - stage3_start).total_seconds() * 1000,
            "icon": "🔮",
            "description": "Synthesized unified intelligence profile",
            "insights_generated": len(fusion.investment_highlights)
        })
        
        self.log(f"Generated {len(fusion.investment_highlights)} fused insights", "SUCCESS")
        
        # ═══════════════════════════════════════════════════════════
        # STAGE 4: INSIGHT CRYSTALLIZATION
        # ═══════════════════════════════════════════════════════════
        self.log("Stage 4: Crystallizing investment insights...", "INSIGHT")
        stage4_start = datetime.now()
        
        fusion = self._crystallize_insights(fusion)
        
        stages.append({
            "stage": "insight_crystallization",
            "name": "Insight Crystallization",
            "status": "completed",
            "duration_ms": (datetime.now() - stage4_start).total_seconds() * 1000,
            "icon": "💎",
            "description": f"Refined {len(fusion.key_metrics_vs_market)} key metric comparisons"
        })
        
        # Calculate fusion confidence
        fusion.fusion_confidence = self._calculate_fusion_confidence(fusion)
        fusion.pipeline_stages = stages
        
        self.log(f"Fusion complete! Confidence: {fusion.fusion_confidence:.0%}", "MERGE")
        
        return fusion
    
    def _extract_private_profile(
        self,
        extraction: Dict[str, Any],
        sector: str,
        company_name: str
    ) -> PrivateDataProfile:
        """Extract structured profile from private data extraction"""
        profile = PrivateDataProfile()
        profile.extraction_timestamp = datetime.now().isoformat()
        profile.sector = sector
        profile.company_name = company_name or extraction.get('company_name', 'Unknown')
        
        # Extract from consolidated data
        consolidated = extraction.get('consolidated_company_data', {})
        
        # Company info
        profile.business_description = (
            extraction.get('consolidated_summary') or 
            consolidated.get('description', '') or
            extraction.get('combined_text', '')[:500]
        )
        
        # Products/Services
        products = consolidated.get('products_services', [])
        if isinstance(products, list):
            profile.products_services = [str(p) for p in products if p][:10]
        
        # Clients
        clients = consolidated.get('clients', []) or consolidated.get('customers', [])
        if isinstance(clients, list):
            profile.clients = [str(c) for c in clients if c][:10]
        
        # Financial data
        financials = consolidated.get('financials', {})
        if isinstance(financials, dict):
            profile.revenue = self._parse_number(financials.get('revenue'))
            profile.ebitda_margin = self._parse_percentage(financials.get('ebitda_margin'))
            profile.net_profit = self._parse_number(financials.get('net_profit'))
        
        # Key metrics
        metrics = consolidated.get('key_metrics', {})
        if isinstance(metrics, dict):
            profile.employee_count = self._parse_number(metrics.get('employees'))
            profile.revenue_growth = self._parse_percentage(metrics.get('growth'))
        
        # Investment highlights
        highlights = consolidated.get('highlights', [])
        if isinstance(highlights, list):
            profile.investment_highlights = [str(h) for h in highlights if h][:8]
        
        # Source files
        files = extraction.get('files', [])
        if isinstance(files, list):
            profile.source_files = [f.get('source_file', '') for f in files if isinstance(f, dict)][:10]
        
        # Calculate confidence
        profile.confidence_score = self._calculate_extraction_confidence(profile)
        
        return profile
    
    async def _aggregate_public_data(self, sector: str) -> PublicDataProfile:
        """Aggregate public data from market intelligence engine"""
        profile = PublicDataProfile()
        profile.sector = sector
        profile.data_freshness = datetime.now().isoformat()
        
        if not self.market_engine:
            return profile
        
        try:
            # Get live market data
            market_data = await self.market_engine.get_complete_market_data(sector)
            
            if market_data:
                # Market metrics
                metrics = market_data.get('metrics', {})
                profile.market_size = metrics.get('market_size', '')
                profile.market_cagr = metrics.get('cagr', '')
                profile.sector_multiples = metrics.get('ev_ebitda_range', '')
                
                # Sentiment
                sentiment = market_data.get('sentiment', {})
                profile.sentiment_score = sentiment.get('score', 0)
                profile.sentiment_label = sentiment.get('label', 'Neutral')
                
                # News
                news = market_data.get('news', [])
                if isinstance(news, list):
                    profile.sector_news = news[:15]
                    profile.news_sources = list(set(n.get('source', '') for n in news if n.get('source')))
                
                # Stocks
                stocks = market_data.get('stocks', [])
                if isinstance(stocks, list):
                    profile.stock_performance = stocks[:10]
                
                # Trends
                chart_data = market_data.get('chart_data', {})
                trends = chart_data.get('industry_trends', [])
                if isinstance(trends, list):
                    profile.industry_trends = trends[:6]
                
                # Growth drivers
                drivers = chart_data.get('growth_drivers', [])
                if isinstance(drivers, list):
                    profile.growth_drivers = drivers[:6]
                
                # Key players
                players = market_data.get('key_players', [])
                if isinstance(players, list):
                    profile.key_players = players[:8]
                
                profile.api_sources = ['DuckDuckGo News', 'yfinance', 'Ollama AI']
        
        except Exception as e:
            self.log(f"Error aggregating public data: {e}", "WARN")
        
        return profile
    
    def _perform_fusion(self, fusion: FusedIntelligenceProfile) -> FusedIntelligenceProfile:
        """
        Perform the actual fusion of private and public data.
        This is where the magic happens - creating insights from the combination.
        """
        private = fusion.private_data
        public = fusion.public_data
        
        # Generate codename (anonymized identifier)
        fusion.codename = self._generate_codename(private.sector, private.sub_sector)
        
        # Valuation context
        if private.ebitda_margin and public.sector_multiples:
            fusion.valuation_context = (
                f"Company EBITDA margin of {private.ebitda_margin:.1f}% "
                f"compares to sector multiples of {public.sector_multiples}. "
            )
            if private.revenue:
                fusion.valuation_context += (
                    f"With revenue of ₹{private.revenue:.0f}Cr, "
                    f"positioned for {public.sentiment_label.lower()} market conditions."
                )
        
        # Competitive position
        if private.products_services and public.key_players:
            fusion.competitive_position = (
                f"Operating in {fusion.sector} with {len(private.products_services)} product lines. "
                f"Key market players include {', '.join(public.key_players[:3])}. "
            )
            if public.market_cagr:
                fusion.competitive_position += f"Market growing at {public.market_cagr}."
        
        # Market opportunity
        if public.market_size and public.growth_drivers:
            fusion.market_opportunity = (
                f"Total addressable market of {public.market_size}. "
                f"Key drivers: {', '.join(public.growth_drivers[:3])}. "
            )
            if public.industry_trends:
                fusion.market_opportunity += f"Aligned with trends: {', '.join(public.industry_trends[:2])}."
        
        # Combine investment highlights from both sources
        combined_highlights = []
        
        # From private data
        for h in private.investment_highlights[:4]:
            combined_highlights.append(f"[COMPANY] {h}")
        
        # From public/market context
        if public.sentiment_label == "Bullish" and public.market_cagr:
            combined_highlights.append(f"[MARKET] Sector showing {public.sentiment_label.lower()} sentiment with {public.market_cagr} CAGR")
        
        if public.growth_drivers:
            combined_highlights.append(f"[MARKET] Benefiting from: {public.growth_drivers[0]}")
        
        fusion.investment_highlights = combined_highlights[:6]
        
        # Risk factors
        risks = []
        if public.sentiment_label == "Bearish":
            risks.append(f"[MARKET] Current {public.sentiment_label.lower()} market sentiment")
        if len(private.clients) < 5:
            risks.append("[CONCENTRATION] Limited client diversification observed")
        if not private.geographic_presence or len(private.geographic_presence) < 2:
            risks.append("[GEOGRAPHIC] Single-market concentration risk")
        
        fusion.risk_factors = risks[:4]
        
        return fusion
    
    def _crystallize_insights(self, fusion: FusedIntelligenceProfile) -> FusedIntelligenceProfile:
        """
        Final refinement - crystallize key metrics vs market comparisons
        """
        private = fusion.private_data
        public = fusion.public_data
        
        comparisons = {}
        
        # Revenue comparison
        if private.revenue:
            comparisons['revenue'] = {
                'company_value': f"₹{private.revenue:.0f}Cr",
                'market_context': public.market_size or 'N/A',
                'insight': 'Strong revenue base' if private.revenue > 100 else 'Growth-stage company'
            }
        
        # Growth comparison
        if private.revenue_growth and public.market_cagr:
            market_cagr_num = self._parse_percentage(public.market_cagr)
            if market_cagr_num:
                outperforming = private.revenue_growth > market_cagr_num
                comparisons['growth'] = {
                    'company_value': f"{private.revenue_growth:.1f}%",
                    'market_value': public.market_cagr,
                    'insight': 'Outperforming market growth' if outperforming else 'In-line with market'
                }
        
        # Margin comparison
        if private.ebitda_margin:
            comparisons['margin'] = {
                'company_value': f"{private.ebitda_margin:.1f}%",
                'market_multiples': public.sector_multiples or 'N/A',
                'insight': 'Strong margins' if private.ebitda_margin > 15 else 'Margin expansion potential'
            }
        
        fusion.key_metrics_vs_market = comparisons
        
        # Calculate data completeness
        fusion.data_completeness = {
            'private': self._calculate_extraction_confidence(private),
            'public': min(1.0, len(public.sector_news) / 10 + len(public.stock_performance) / 5) / 2,
            'fusion': self._calculate_fusion_confidence(fusion)
        }
        
        return fusion
    
    def _generate_codename(self, sector: str, sub_sector: str = "") -> str:
        """Generate anonymous codename for the company"""
        import random
        
        sector_prefixes = {
            'technology': ['Phoenix', 'Nexus', 'Quantum', 'Atlas', 'Vertex'],
            'manufacturing': ['Titan', 'Forge', 'Apex', 'Delta', 'Vanguard'],
            'healthcare': ['Pulse', 'Vita', 'Aether', 'Nova', 'Zenith'],
            'logistics': ['Orbit', 'Vector', 'Meridian', 'Conduit', 'Transit'],
            'financial': ['Summit', 'Sterling', 'Citadel', 'Pinnacle', 'Fortress'],
            'consumer': ['Horizon', 'Beacon', 'Mosaic', 'Prism', 'Cascade'],
            'entertainment': ['Spectrum', 'Aurora', 'Eclipse', 'Stellar', 'Radiant'],
        }
        
        sector_key = sector.lower().split()[0] if sector else 'technology'
        prefixes = sector_prefixes.get(sector_key, ['Alpha', 'Beta', 'Gamma', 'Delta', 'Omega'])
        
        prefix = random.choice(prefixes)
        suffix = f"{random.randint(100, 999)}"
        
        return f"Project {prefix}-{suffix}"
    
    def _count_data_points(self, profile: PrivateDataProfile) -> int:
        """Count non-empty data points in private profile"""
        count = 0
        if profile.company_name: count += 1
        if profile.revenue: count += 1
        if profile.ebitda_margin: count += 1
        if profile.business_description: count += 1
        count += len(profile.products_services)
        count += len(profile.clients)
        count += len(profile.investment_highlights)
        return count
    
    def _count_public_data_points(self, profile: PublicDataProfile) -> int:
        """Count data points in public profile"""
        count = 0
        if profile.market_size: count += 1
        if profile.market_cagr: count += 1
        count += len(profile.sector_news)
        count += len(profile.stock_performance)
        count += len(profile.industry_trends)
        return count
    
    def _calculate_extraction_confidence(self, profile: PrivateDataProfile) -> float:
        """Calculate confidence score for extraction quality"""
        score = 0.0
        max_score = 10.0
        
        if profile.company_name: score += 1
        if profile.revenue: score += 2
        if profile.ebitda_margin: score += 2
        if profile.business_description and len(profile.business_description) > 100: score += 1
        if len(profile.products_services) >= 3: score += 1
        if len(profile.clients) >= 2: score += 1
        if len(profile.investment_highlights) >= 3: score += 2
        
        return min(1.0, score / max_score)
    
    def _calculate_fusion_confidence(self, fusion: FusedIntelligenceProfile) -> float:
        """Calculate overall fusion confidence"""
        private_conf = fusion.private_data.confidence_score
        
        public_conf = 0.5  # Base
        if fusion.public_data.sector_news:
            public_conf += 0.2
        if fusion.public_data.stock_performance:
            public_conf += 0.2
        if fusion.public_data.market_size:
            public_conf += 0.1
        
        # Fusion quality
        fusion_quality = 0.5
        if fusion.investment_highlights:
            fusion_quality += 0.3
        if fusion.key_metrics_vs_market:
            fusion_quality += 0.2
        
        return (private_conf * 0.4 + public_conf * 0.3 + fusion_quality * 0.3)
    
    def _parse_number(self, value: Any) -> Optional[float]:
        """Parse numeric value from various formats"""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            # Remove currency symbols and units
            cleaned = re.sub(r'[₹$,\s]', '', value)
            cleaned = re.sub(r'(Cr|crore|M|Mn|million|B|billion|L|lakh)', '', cleaned, flags=re.I)
            try:
                return float(cleaned)
            except:
                return None
        return None
    
    def _parse_percentage(self, value: Any) -> Optional[float]:
        """Parse percentage value"""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            cleaned = value.replace('%', '').strip()
            try:
                return float(cleaned)
            except:
                return None
        return None
    
    def to_ppt_data(self, fusion: FusedIntelligenceProfile) -> Dict[str, Any]:
        """
        Convert fused profile to format expected by PPT generator.
        This bridges the fusion output to presentation input.
        """
        private = fusion.private_data
        public = fusion.public_data
        
        return {
            # Identity
            'codename': fusion.codename,
            'sector': fusion.sector,
            'sub_sector': fusion.sub_sector,
            
            # From private data
            'company_description': private.business_description,
            'products_services': private.products_services,
            'clients': private.clients,
            'revenue': private.revenue,
            'ebitda_margin': private.ebitda_margin,
            'employee_count': private.employee_count,
            'certifications': private.certifications,
            
            # From public data (market intel)
            'market_size': public.market_size,
            'market_cagr': public.market_cagr,
            'sector_multiples': public.sector_multiples,
            'industry_trends': public.industry_trends,
            'growth_drivers': public.growth_drivers,
            'key_players': public.key_players,
            'market_sentiment': public.sentiment_label,
            
            # Fused insights
            'valuation_context': fusion.valuation_context,
            'competitive_position': fusion.competitive_position,
            'market_opportunity': fusion.market_opportunity,
            'investment_highlights': fusion.investment_highlights,
            'risk_factors': fusion.risk_factors,
            'metrics_vs_market': fusion.key_metrics_vs_market,
            
            # Metadata
            'data_sources': {
                'private': private.source_files,
                'public': public.api_sources + public.news_sources[:5],
            },
            'fusion_confidence': fusion.fusion_confidence,
            'pipeline_stages': fusion.pipeline_stages,
        }


# Singleton instance for API use
_fusion_engine: Optional[DataFusionEngine] = None

def get_fusion_engine() -> DataFusionEngine:
    """Get or create the fusion engine singleton"""
    global _fusion_engine
    if _fusion_engine is None:
        _fusion_engine = DataFusionEngine(verbose=True)
    return _fusion_engine


async def create_fused_profile(
    extraction: Dict[str, Any],
    sector: str,
    company_name: str = "",
    include_market_intel: bool = True
) -> Tuple[FusedIntelligenceProfile, Dict[str, Any]]:
    """
    Convenience function to create a fused profile.
    Returns both the profile and PPT-ready data.
    """
    engine = get_fusion_engine()
    fusion = await engine.create_fusion_profile(
        extraction, sector, company_name, include_market_intel
    )
    ppt_data = engine.to_ppt_data(fusion)
    return fusion, ppt_data
