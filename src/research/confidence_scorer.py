"""
Confidence Scoring Engine for Web Research
==========================================

Per Problem Statement Requirements:
- Citation Integrity (10%): All claims backed by valid URLs/file references
- Data Fusion (20%): Public + Private data coherently blended
- Quality scoring for every extracted fact

This module provides:
1. Per-fact confidence scoring based on source reliability
2. Cross-source validation (multiple sources = higher confidence)
3. Source quality assessment (domain authority, freshness, relevance)
4. Audit trail for citations
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from urllib.parse import urlparse


@dataclass
class SourceQuality:
    """Quality assessment of a single source"""
    url: str
    domain: str
    authority_score: float  # 0.0 - 1.0 based on domain reputation
    freshness_score: float  # 0.0 - 1.0 based on content date
    relevance_score: float  # 0.0 - 1.0 based on content match
    content_length: int
    has_statistics: bool
    extraction_success: bool
    fetch_time_ms: float
    
    @property
    def overall_score(self) -> float:
        """Weighted overall quality score"""
        weights = {
            'authority': 0.35,
            'freshness': 0.25,
            'relevance': 0.30,
            'has_stats': 0.10
        }
        return (
            self.authority_score * weights['authority'] +
            self.freshness_score * weights['freshness'] +
            self.relevance_score * weights['relevance'] +
            (1.0 if self.has_statistics else 0.3) * weights['has_stats']
        )


@dataclass
class ExtractedFact:
    """A single fact with confidence tracking"""
    fact_type: str  # 'metric', 'description', 'trend', 'news', 'product', 'certification'
    key: str
    value: Any
    source_url: str
    source_domain: str
    extraction_method: str  # 'regex', 'llm', 'structured'
    confidence: float  # 0.0 - 1.0
    supporting_sources: int = 1  # Number of sources that confirm this
    source_quote: str = ""  # Exact text from source
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ResearchSession:
    """Complete research session with all facts and sources"""
    company_name: str
    sector: str
    start_time: str
    facts: List[ExtractedFact] = field(default_factory=list)
    sources: List[SourceQuality] = field(default_factory=list)
    overall_confidence: float = 0.0
    
    def add_fact(self, fact: ExtractedFact) -> None:
        """Add fact with cross-validation against existing facts"""
        # Check for duplicate/confirming facts
        for existing in self.facts:
            if existing.key == fact.key and existing.fact_type == fact.fact_type:
                # Same fact from different source - increases confidence
                if self._values_match(existing.value, fact.value):
                    existing.supporting_sources += 1
                    existing.confidence = min(1.0, existing.confidence + 0.15)
                    print(f"      ✓ Cross-validated: {fact.key} (now {existing.supporting_sources} sources)")
                    return
        
        self.facts.append(fact)
    
    def _values_match(self, v1: Any, v2: Any) -> bool:
        """Check if two values represent the same fact"""
        if v1 == v2:
            return True
        
        # Numeric similarity (within 10%)
        try:
            n1 = float(re.sub(r'[^\d.]', '', str(v1)))
            n2 = float(re.sub(r'[^\d.]', '', str(v2)))
            if n1 > 0 and n2 > 0:
                return abs(n1 - n2) / max(n1, n2) < 0.1
        except:
            pass
        
        # String similarity
        s1, s2 = str(v1).lower(), str(v2).lower()
        return s1 in s2 or s2 in s1
    
    def calculate_overall_confidence(self) -> float:
        """Calculate overall research confidence"""
        if not self.facts:
            return 0.0
        
        # Weighted by fact importance
        weights = {
            'metric': 1.5,
            'description': 1.0,
            'product': 1.2,
            'certification': 1.3,
            'trend': 1.0,
            'news': 0.8
        }
        
        total_weight = 0
        weighted_confidence = 0
        
        for fact in self.facts:
            w = weights.get(fact.fact_type, 1.0)
            total_weight += w
            weighted_confidence += fact.confidence * w
        
        base_confidence = weighted_confidence / total_weight if total_weight > 0 else 0
        
        # Bonus for multiple high-quality sources
        source_bonus = min(0.2, len([s for s in self.sources if s.overall_score > 0.6]) * 0.03)
        
        # Bonus for cross-validated facts
        cross_validated = len([f for f in self.facts if f.supporting_sources > 1])
        validation_bonus = min(0.15, cross_validated * 0.03)
        
        self.overall_confidence = min(1.0, base_confidence + source_bonus + validation_bonus)
        return self.overall_confidence
    
    def get_citations(self) -> List[Dict]:
        """Generate citations for all facts"""
        citations = []
        for fact in self.facts:
            citations.append({
                'claim': f"{fact.key}: {fact.value}",
                'type': fact.fact_type,
                'source_url': fact.source_url,
                'source_domain': fact.source_domain,
                'confidence': fact.confidence,
                'supporting_sources': fact.supporting_sources,
                'source_quote': fact.source_quote[:200] if fact.source_quote else '',
                'extraction_method': fact.extraction_method
            })
        return citations


# ============================================================================
# DOMAIN AUTHORITY DATABASE
# ============================================================================

DOMAIN_AUTHORITY = {
    # High authority sources (0.9+)
    'statista.com': 0.95,
    'ibef.org': 0.92,
    'wikipedia.org': 0.85,
    'economictimes.indiatimes.com': 0.88,
    'business-standard.com': 0.87,
    'moneycontrol.com': 0.86,
    'livemint.com': 0.85,
    'reuters.com': 0.95,
    'bloomberg.com': 0.95,
    'ft.com': 0.92,
    
    # Industry reports (0.85+)
    'mordorintelligence.com': 0.82,
    'grandviewresearch.com': 0.80,
    'marketresearch.com': 0.80,
    'researchandmarkets.com': 0.82,
    'imarcgroup.com': 0.78,
    
    # Company sources (0.75+)
    'linkedin.com': 0.70,
    'glassdoor.com': 0.65,
    'ambitionbox.com': 0.60,
    
    # General news (0.7+)
    'thehindu.com': 0.78,
    'hindustantimes.com': 0.75,
    'ndtv.com': 0.72,
    'indiatoday.in': 0.70,
    
    # Default for unknown domains
    'default': 0.50
}


def get_domain_authority(url: str) -> float:
    """Get authority score for a domain"""
    try:
        domain = urlparse(url).netloc.lower()
        # Remove www prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Check exact match
        if domain in DOMAIN_AUTHORITY:
            return DOMAIN_AUTHORITY[domain]
        
        # Check partial match
        for known_domain, score in DOMAIN_AUTHORITY.items():
            if known_domain in domain or domain in known_domain:
                return score
        
        # Check TLD-based scoring
        if domain.endswith('.gov.in') or domain.endswith('.gov'):
            return 0.90
        elif domain.endswith('.edu') or domain.endswith('.ac.in'):
            return 0.85
        elif domain.endswith('.org'):
            return 0.70
        
        return DOMAIN_AUTHORITY['default']
    except:
        return DOMAIN_AUTHORITY['default']


def assess_content_freshness(content: str) -> float:
    """Assess how fresh/recent the content is"""
    current_year = datetime.now().year
    
    # Look for year mentions
    years_found = re.findall(r'20[12][0-9]', content)
    if years_found:
        latest_year = max(int(y) for y in years_found)
        years_old = current_year - latest_year
        
        if years_old <= 0:
            return 1.0  # Current year
        elif years_old == 1:
            return 0.85
        elif years_old == 2:
            return 0.70
        elif years_old == 3:
            return 0.50
        else:
            return 0.30
    
    # Look for relative time indicators
    if any(term in content.lower() for term in ['latest', 'recent', 'new', 'updated', '2024', '2025', '2026']):
        return 0.80
    
    return 0.50  # Default


def assess_content_relevance(content: str, search_query: str, company_name: str = "") -> float:
    """Assess how relevant the content is to the search"""
    content_lower = content.lower()
    query_terms = search_query.lower().split()
    
    # Count query term matches
    matches = sum(1 for term in query_terms if term in content_lower and len(term) > 3)
    term_score = min(1.0, matches / max(len(query_terms), 1))
    
    # Company name presence (if provided)
    company_score = 0.3  # Default bonus
    if company_name:
        company_lower = company_name.lower()
        if company_lower in content_lower:
            company_score = 0.5
        elif any(part in content_lower for part in company_lower.split() if len(part) > 3):
            company_score = 0.3
    
    # Business/financial content indicators
    business_terms = ['revenue', 'growth', 'market', 'industry', 'company', 'business', 
                      'profit', 'margin', 'cagr', 'million', 'billion', 'crore']
    business_score = min(1.0, sum(1 for t in business_terms if t in content_lower) / 5)
    
    return min(1.0, term_score * 0.4 + company_score * 0.3 + business_score * 0.3)


def create_source_quality(
    url: str,
    content: str,
    search_query: str = "",
    company_name: str = "",
    fetch_time_ms: float = 0,
    extraction_success: bool = True
) -> SourceQuality:
    """Create a SourceQuality assessment"""
    domain = urlparse(url).netloc
    
    # Check for statistics
    has_stats = bool(re.search(
        r'(?:₹|Rs|USD|\$|%|billion|million|crore|CAGR|growth|revenue|margin)',
        content,
        re.IGNORECASE
    ))
    
    return SourceQuality(
        url=url,
        domain=domain,
        authority_score=get_domain_authority(url),
        freshness_score=assess_content_freshness(content),
        relevance_score=assess_content_relevance(content, search_query, company_name),
        content_length=len(content),
        has_statistics=has_stats,
        extraction_success=extraction_success,
        fetch_time_ms=fetch_time_ms
    )


def calculate_fact_confidence(
    value: Any,
    source_quality: SourceQuality,
    extraction_method: str,
    has_quote: bool = False
) -> float:
    """Calculate confidence for a single extracted fact"""
    
    # Base confidence from extraction method
    method_scores = {
        'structured': 0.90,  # From structured data (Excel, JSON)
        'regex': 0.75,       # Pattern-matched from text
        'llm': 0.65,         # LLM-extracted
        'inferred': 0.50     # Calculated/derived
    }
    base_confidence = method_scores.get(extraction_method, 0.60)
    
    # Source quality modifier
    source_modifier = source_quality.overall_score
    
    # Quote bonus (exact text from source = more reliable)
    quote_bonus = 0.10 if has_quote else 0
    
    # Combine
    confidence = base_confidence * 0.5 + source_modifier * 0.4 + quote_bonus
    
    return min(1.0, max(0.1, confidence))


# ============================================================================
# VISUAL INTELLIGENCE QUALITY SCORING
# ============================================================================

@dataclass
class ImageQuality:
    """Quality assessment for visual intelligence"""
    url: str
    source: str
    query: str
    width: int
    height: int
    aspect_ratio: float
    has_logo_risk: bool  # Detected potential logo/brand
    relevance_score: float
    quality_score: float  # Based on resolution, aspect ratio
    
    @property
    def overall_score(self) -> float:
        """Overall image quality score"""
        if self.has_logo_risk:
            return max(0.1, self.quality_score * 0.3)  # Heavy penalty for logo risk
        
        return self.quality_score * 0.4 + self.relevance_score * 0.6


def assess_image_quality(
    url: str,
    width: int,
    height: int,
    query: str,
    source: str,
    title: str = ""
) -> ImageQuality:
    """Assess quality of an image for visual intelligence"""
    
    # Aspect ratio (prefer 16:9 or 4:3 for PPT)
    aspect_ratio = width / height if height > 0 else 0
    
    # Quality based on resolution
    pixels = width * height
    if pixels >= 1920 * 1080:
        quality_score = 1.0
    elif pixels >= 1280 * 720:
        quality_score = 0.85
    elif pixels >= 800 * 600:
        quality_score = 0.70
    elif pixels >= 400 * 300:
        quality_score = 0.50
    else:
        quality_score = 0.30
    
    # Aspect ratio bonus for PPT-friendly ratios
    if 1.2 <= aspect_ratio <= 2.0:  # Landscape
        quality_score *= 1.1
    elif 0.5 <= aspect_ratio <= 0.9:  # Portrait
        quality_score *= 0.9
    
    # Relevance based on URL and title matching query
    url_lower = url.lower()
    title_lower = title.lower()
    query_terms = query.lower().split()
    
    term_matches = sum(1 for term in query_terms 
                       if term in url_lower or term in title_lower)
    relevance_score = min(1.0, term_matches / max(len(query_terms), 1) + 0.3)
    
    # Logo/brand risk detection
    logo_keywords = ['logo', 'brand', 'official', 'trademark', 'company-logo', 
                     'corporate', 'watermark', 'favicon']
    has_logo_risk = any(kw in url_lower or kw in title_lower for kw in logo_keywords)
    
    return ImageQuality(
        url=url,
        source=source,
        query=query,
        width=width,
        height=height,
        aspect_ratio=aspect_ratio,
        has_logo_risk=has_logo_risk,
        relevance_score=relevance_score,
        quality_score=min(1.0, quality_score)
    )


# ============================================================================
# RESEARCH QUALITY REPORT
# ============================================================================

def generate_quality_report(session: ResearchSession) -> str:
    """Generate a detailed quality report for the research session"""
    
    report = []
    report.append("=" * 60)
    report.append(f"RESEARCH QUALITY REPORT: {session.company_name}")
    report.append("=" * 60)
    
    # Overall metrics
    session.calculate_overall_confidence()
    report.append(f"\n📊 OVERALL CONFIDENCE: {session.overall_confidence:.0%}")
    report.append(f"   Total Facts Extracted: {len(session.facts)}")
    report.append(f"   Sources Used: {len(session.sources)}")
    
    # Cross-validated facts
    cross_validated = [f for f in session.facts if f.supporting_sources > 1]
    report.append(f"   Cross-Validated Facts: {len(cross_validated)}")
    
    # Source quality breakdown
    report.append("\n📰 SOURCE QUALITY:")
    for src in sorted(session.sources, key=lambda s: s.overall_score, reverse=True)[:5]:
        report.append(f"   • {src.domain}: {src.overall_score:.0%}")
        report.append(f"     Authority: {src.authority_score:.0%}, "
                     f"Freshness: {src.freshness_score:.0%}, "
                     f"Relevance: {src.relevance_score:.0%}")
    
    # Fact confidence breakdown
    report.append("\n📋 FACT CONFIDENCE:")
    fact_types = {}
    for fact in session.facts:
        if fact.fact_type not in fact_types:
            fact_types[fact.fact_type] = []
        fact_types[fact.fact_type].append(fact)
    
    for fact_type, facts in fact_types.items():
        avg_conf = sum(f.confidence for f in facts) / len(facts)
        report.append(f"   {fact_type.upper()}: {len(facts)} facts, avg confidence {avg_conf:.0%}")
    
    # High confidence facts
    high_conf = [f for f in session.facts if f.confidence >= 0.75]
    report.append(f"\n✅ HIGH-CONFIDENCE FACTS ({len(high_conf)}):")
    for fact in high_conf[:5]:
        report.append(f"   • {fact.key}: {fact.value} ({fact.confidence:.0%})")
    
    # Low confidence facts (need review)
    low_conf = [f for f in session.facts if fact.confidence < 0.5]
    if low_conf:
        report.append(f"\n⚠️ LOW-CONFIDENCE FACTS ({len(low_conf)}) - Review needed:")
        for fact in low_conf[:3]:
            report.append(f"   • {fact.key}: {fact.value} ({fact.confidence:.0%})")
    
    report.append("\n" + "=" * 60)
    
    return "\n".join(report)
