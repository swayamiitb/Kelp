# Prompt-Only Pipeline Documentation

## Overview

The **Prompt-Only Pipeline** enables generation of complete M&A investment teasers using **only a company name or description** - no private data files required. This feature uses:

1. **Deep Web Research** - Gathers company public information from the internet
2. **AI-Powered Analysis** - Uses Janus AI for intelligent information extraction
3. **Problem Statement-Aligned Recommendations** - Generates suggestions aligned with M&A teaser requirements
4. **Market Intelligence** - Incorporates current market trends and news

## API Endpoints

### 1. Generate PPT from Prompt Only

```
POST /api/v1/generate-prompt-only
```

**Form Parameters:**
- `company_prompt` (required): Company name or description (e.g., "Gati Limited logistics India")
- `sector` (optional): Sector hint - Manufacturing, D2C, Pharma, Technology, Logistics, Entertainment
- `analysis_prompt` (optional): Specific analysis focus (e.g., "focus on growth trajectory")
- `research_depth` (optional): How deep to research - 'quick', 'standard', 'thorough', 'exhaustive'

**Response:**
```json
{
    "job_id": "abc12345",
    "status": "pending",
    "mode": "prompt_only",
    "research_depth": "thorough",
    "message": "Starting deep web research for company information...",
    "status_url": "/api/v1/status/abc12345",
    "websocket_url": "/ws/progress/abc12345"
}
```

### 2. Get Smart Recommendations

```
POST /api/v1/smart-recommendations
```

**Form Parameters:**
- `company_context` (optional): Company name or context
- `sector` (optional): Sector for recommendations
- `current_prompt` (optional): User's current prompt for contextual suggestions
- `include_market_intel` (optional): Whether to fetch current market intelligence (default: true)

**Response:**
```json
{
    "recommendations": [
        {
            "prompt": "Analyze throughput growth performance and trajectory",
            "category": "financial_analysis",
            "relevance_score": 0.9,
            "rationale": "Key metric for Logistics sector slide 2 as per M&A teaser requirements",
            "slide_impact": ["slide2"],
            "market_context": "Critical for Logistics sector valuation"
        }
    ],
    "sector": "Logistics",
    "source": "janus_ai"
}
```

### 3. Get Supported Sectors

```
GET /api/v1/sectors
```

Returns list of sectors with their specific focus areas, metrics, and investment hooks.

### 4. Get M&A Teaser Requirements

```
GET /api/v1/teaser-requirements
```

Returns the complete M&A teaser requirements including slide structure and evaluation criteria.

## How It Works

### Research Flow

1. **Prompt Analysis**: Janus AI extracts company name and classifies sector
2. **Web Research**: AdvancedResearchEngine searches for company information
3. **Content Extraction**: AI extracts structured data (description, products, metrics)
4. **Synthetic Document**: Builds a research document suitable for PPT generation
5. **Pipeline Integration**: Feeds into main pipeline for PPT generation

### Sector-Specific Metrics

Each sector has tailored metrics from the problem statement:

| Sector | Slide 2 Metrics | Slide 3 Hooks |
|--------|----------------|---------------|
| **Manufacturing** | Revenue CAGR 15%+, EBITDA 20%+ | Proprietary portfolio, entry barriers |
| **D2C** | Revenue CAGR 65%+, LTV/CAC >7x | Top-ranked positioning, profitability |
| **Pharma** | R&D efficiency, approval success rate | Patent moat, regulatory advantages |
| **Technology** | ARR growth, retention rate | Product-market fit, network effects |
| **Logistics** | Throughput growth, cost per delivery | Capital efficiency, consolidation play |

### Recommendation Categories

1. **financial_analysis** - Deep dive into financial performance
2. **competitive_positioning** - Market position and advantages
3. **growth_opportunities** - Future growth drivers
4. **operational_efficiency** - Operational metrics and scalability
5. **risk_assessment** - Risk factors and mitigation
6. **deal_rationale** - Investment thesis and deal attractiveness

## Usage Example

```python
import asyncio
from src.prompt_only_pipeline import PromptOnlyPipeline, get_smart_recommendations

async def generate_teaser():
    # Initialize pipeline
    async with PromptOnlyPipeline() as pipeline:
        # Research company from prompt only
        context = await pipeline.research_company(
            "Gati Limited logistics company India",
            depth="thorough"
        )
        
        print(f"Found: {context.company_name} ({context.sector})")
        print(f"Confidence: {context.confidence_score:.0%}")
        
        # Build synthetic document
        doc = pipeline.build_synthetic_document(context)
        
        # Get recommendations
        recs = await pipeline.generate_smart_recommendations(
            context=context,
            include_market_intel=True
        )
        
        return context, doc, recs

asyncio.run(generate_teaser())
```

## Web UI Usage

In the KELP web interface:

1. **Prompt-Only Mode**: Click "Generate from Prompt" 
2. Enter just the company name (e.g., "TCS", "Infosys", "Gati")
3. Optionally select sector for better recommendations
4. Click "Research & Generate"
5. System will:
   - Search the web for company information
   - Extract key metrics and data
   - Generate sector-aligned recommendations
   - Produce full M&A teaser PPT

## Quality Without Compromise

Even without uploaded files, the system maintains quality by:

1. **Multiple Web Sources**: Searches multiple queries per company
2. **AI Knowledge Base**: Falls back to Janus knowledge if web search limited
3. **Sector Alignment**: Always applies sector-specific metrics from problem statement
4. **Source Attribution**: Every claim traceable to web source or AI knowledge
5. **Confidence Scoring**: Transparent about research completeness

## Files Created

- `src/prompt_only_pipeline.py` - Main prompt-only pipeline implementation
- API endpoints in `api/main.py`:
  - `/api/v1/generate-prompt-only`
  - `/api/v1/smart-recommendations`
  - `/api/v1/sectors`
  - `/api/v1/teaser-requirements`
