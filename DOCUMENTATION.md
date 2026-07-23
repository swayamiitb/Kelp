# KELP Deal Flow Platform - Complete Documentation

**AI-Powered Investment Teaser Generator**  
**Version 2.0** | **February 2026**

---

## Table of Contents

- [Part 1: Technical Documentation](#part-1-technical-documentation)
  - [1.1 Project Overview](#11-project-overview)
  - [1.2 Architecture](#12-architecture)
  - [1.3 Core Components](#13-core-components)
  - [1.4 AI Pipeline Flow](#14-ai-pipeline-flow)
  - [1.5 Technology Stack](#15-technology-stack)
  - [1.6 API Reference](#16-api-reference)
  - [1.7 Output Specifications](#17-output-specifications)
- [Part 2: Setup & Installation Guide](#part-2-setup--installation-guide)
  - [2.1 System Requirements](#21-system-requirements)
  - [2.2 Pre-requisites](#22-pre-requisites)
  - [2.3 Installation Steps](#23-installation-steps)
  - [2.4 Starting the Application](#24-starting-the-application)
  - [2.5 Testing the Setup](#25-testing-the-setup)
  - [2.6 Troubleshooting](#26-troubleshooting)

---

# Part 1: Technical Documentation

## 1.1 Project Overview

KELP Deal Flow Platform is an AI-powered solution that automates the generation of **Blind Investment Teasers** for M&A (Mergers & Acquisitions) advisory. The platform transforms raw company data into professionally formatted, anonymized PowerPoint presentations.

### Problem Solved

Investment advisors traditionally spend **10-15 hours** manually:
- Researching target companies
- Extracting financial data from various sources
- Formatting Investment Teasers (3-slide summaries)
- Anonymizing content to maintain confidentiality

KELP reduces this to **~2 minutes** with AI automation.

### Key Features

| Feature | Description |
|---------|-------------|
| **Hybrid Data Ingestion** | Combines private data (Excel/PDF) with public web research |
| **Visual Intelligence** | AI-powered image sourcing using Janus Pro 7B |
| **Sector-Aware Processing** | Automatically adapts content for 6+ industry sectors |
| **Blind Factor** | Anonymizes all company-identifying information |
| **Native Charts** | Generates editable PowerPoint charts (not images) |
| **Citation System** | Tracks and documents all data sources |
| **Real-time Progress** | WebSocket-based live progress updates |

---

## 1.2 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND (Web UI)                               │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌──────────────┐  │
│  │  Landing Page │  │ Upload Panel  │  │Progress View  │  │ Download/View│  │
│  └───────────────┘  └───────────────┘  └───────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼ HTTP/WebSocket
┌─────────────────────────────────────────────────────────────────────────────┐
│                           API LAYER (FastAPI)                                │
│                           Port: 8000                                         │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Endpoints:                                                             │  │
│  │  POST /api/v1/generate      - Start PPT generation                    │  │
│  │  GET  /api/v1/status/{id}   - Check job progress                      │  │
│  │  GET  /api/v1/download/{id} - Download generated PPT                  │  │
│  │  WS   /ws/progress/{id}     - Real-time progress updates              │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PIPELINE V5 ENHANCED                                  │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐      │
│  │Data Ingest  │──▶│Sector Class │──▶│Web Research │──▶│Content Gen  │      │
│  └─────────────┘   └─────────────┘   └─────────────┘   └─────────────┘      │
│         │                                                     │              │
│         ▼                                                     ▼              │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐      │
│  │Image Fetch  │──▶│Data Fusion  │──▶│PPT Generate │──▶│Citation Gen │      │
│  └─────────────┘   └─────────────┘   └─────────────┘   └─────────────┘      │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
         ┌────────────────────────────┼────────────────────────────┐
         ▼                            ▼                            ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│  Janus Pro 7B   │       │ Ollama (LLM)    │       │  DuckDuckGo     │
│  (Vision/Text)  │       │ qwen2.5:7b      │       │  (Image Search) │
│  LOCAL GPU      │       │ LOCAL           │       │  WEB API        │
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

---

## 1.3 Core Components

### Directory Structure

```
IITB-Hackathon/
├── api/
│   ├── main.py                 # FastAPI server (endpoints, WebSocket)
│   └── mock_market.py          # Market data mock for testing
├── config/
│   └── settings.py             # All configurations (paths, branding, LLM)
├── frontend/
│   ├── index.html              # Main app UI
│   ├── landing.html            # Landing page
│   ├── app.js                  # Frontend logic (165KB)
│   ├── styles.css              # Main styles
│   └── landing.css             # Landing styles
├── src/
│   ├── content_generation/     # LLM-powered content creation
│   │   ├── investment_content_generator.py  # Janus-powered teaser content
│   │   ├── data_enrichment_engine.py        # GPU-accelerated enrichment
│   │   └── advanced_research_engine.py      # Web research with Janus
│   ├── data_ingestion/         # File parsing (PDF, Excel, MD)
│   │   ├── company_data_loader.py           # Multi-format loader
│   │   └── markdown_parser.py               # MD file processor
│   ├── image_intelligence/     # AI image pipeline
│   │   ├── ai_image_pipeline.py             # Janus query + DDG fetch
│   │   └── sector_image_fetcher.py          # Sector-based fallback
│   ├── presentation/           # PPT generation
│   │   └── enhanced_kelp_generator.py       # Main PPT builder (1677 lines)
│   ├── citation/               # Source documentation
│   │   └── citation_generator.py            # DOCX citation builder
│   ├── sector_intelligence/    # Sector classification
│   │   └── sector_classifier.py             # AI sector detection
│   ├── vision/                 # Janus Pro integration
│   │   ├── janus_engine.py                  # Janus Pro 7B wrapper
│   │   └── vl_engine.py                     # Vision-Language engine
│   └── web_scraping/           # Web research
│       └── web_scraper.py                   # DuckDuckGo + content extraction
├── pipeline_v5_enhanced.py     # Main orchestration pipeline (66KB)
├── requirements.txt            # Python dependencies
├── Company Data/               # Input: company documents
└── output/                     # Output: generated PPTs and citations
```

### Key Modules

#### 1. `pipeline_v5_enhanced.py` (Main Pipeline)
The orchestrator that coordinates all components in sequence:
1. Loads company data from markdown/PDF/Excel
2. Classifies sector using AI
3. Initiates parallel image fetching (background)
4. Runs web research for market intelligence
5. Generates investment content via Janus LLM
6. Creates 4-slide PPT with native charts
7. Generates citation document

#### 2. `investment_content_generator.py` (Content AI)
Uses Janus Pro 7B to generate:
- Business overview bullets
- Investment highlights
- Growth story callouts
- Segment/geographic distributions
- Dynamic chart data

Features:
- 30-second timeout per LLM call (prevents hangs)
- Batch parallelization for faster generation
- Fallback content if LLM fails

#### 3. `enhanced_kelp_generator.py` (PPT Builder)
Generates professional 4-slide presentations:
- **Slide 1:** Cover with company codename
- **Slide 2:** Business Overview (metrics, products, customers)
- **Slide 3:** Financial Performance (charts, growth drivers)
- **Slide 4:** Investment Highlights (key selling points)

Features:
- Kelp brand colors and typography
- Native editable charts (not images)
- Dynamic image placement
- Anonymization enforcement

#### 4. `ai_image_pipeline.py` (Visual AI)
AI-powered image sourcing:
- Uses Janus to generate intelligent search queries
- DuckDuckGo image search (no API key needed)
- Quality scoring (size, aspect ratio)
- Fallback placeholder generation
- Speed mode for faster generation

---

## 1.4 AI Pipeline Flow

```
Input: Company Folder (markdown, PDF, Excel files)
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 1: DATA INGESTION (5%)                                 │
│ • Load all files from company folder                        │
│ • Parse PDF (PyPDF2, pdfplumber)                           │
│ • Parse Excel (openpyxl, pandas)                           │
│ • Parse Markdown (built-in)                                │
│ Output: Raw text content (10-50KB)                         │
└─────────────────────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 2: SECTOR CLASSIFICATION (10%)                         │
│ • Keyword matching + AI analysis                           │
│ • Supported sectors: Manufacturing, Electronics, Pharma,   │
│   Technology, Logistics, Entertainment                      │
│ Output: Sector string (e.g., "Manufacturing & Industrials")│
└─────────────────────────────────────────────────────────────┘
                    │
                    ├──────────────────────────────────────────┐
                    ▼                                          ▼
┌─────────────────────────────────────┐  ┌─────────────────────────────────────┐
│ STEP 2.5: PARALLEL IMAGE FETCH     │  │ STEP 3: WEB RESEARCH (25-50%)       │
│ (Background Task)                   │  │ • Generate search queries via Janus │
│ • AI query generation               │  │ • DuckDuckGo web search             │
│ • DuckDuckGo image search           │  │ • Content extraction from URLs      │
│ • Quality filtering                 │  │ • Market size, trends, competitors  │
│ Output: 6-12 images per PPT         │  │ Output: Market intelligence dict    │
└─────────────────────────────────────┘  └─────────────────────────────────────┘
                    │                                          │
                    └──────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 4: CONTENT GENERATION (50-75%)                         │
│ • Business overview (5-6 bullets)                           │
│ • Investment highlights (5 items with titles)               │
│ • Growth drivers (4 points)                                │
│ • Chart data extraction (bar, pie)                         │
│ • Segment/geographic distribution                          │
│ Engine: Janus Pro 7B (local GPU)                           │
│ Output: InvestmentContent dataclass                         │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 5: ANONYMIZATION (75-80%)                              │
│ • Replace company name with "The Company" or "Target"       │
│ • Remove location-specific identifiers                      │
│ • Keep all numbers and metrics accurate                    │
│ Output: Anonymized content                                  │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 6: PPT GENERATION (80-95%)                             │
│ • Create 4-slide PPT using python-pptx                     │
│ • Apply Kelp branding (colors, fonts, footer)              │
│ • Insert native charts (editable, not images)              │
│ • Place images from parallel fetch                         │
│ • Dynamic layout based on content                          │
│ Output: .pptx file (2-5MB)                                 │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────┐
│ STEP 7: CITATION GENERATION (95-100%)                       │
│ • Document all data sources                                │
│ • Link claims to URLs or file references                   │
│ • Generate Word document                                   │
│ Output: .docx citation file                                │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
Output: investment_teaser_{codename}.pptx + citations.docx
```

---

## 1.5 Technology Stack

### Core Technologies

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| **Backend** | Python | 3.10+ | Core language |
| **API** | FastAPI | 0.100+ | REST API server |
| **Server** | Uvicorn | 0.20+ | ASGI server |
| **Frontend** | HTML/CSS/JS | - | Web interface |

### AI/ML Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Primary LLM** | Janus Pro 7B | Text generation, image queries |
| **Backup LLM** | Ollama (qwen2.5:7b) | Fallback text generation |
| **GPU Framework** | PyTorch 2.1+ | Model inference |
| **Transformers** | HuggingFace 4.36+ | Model loading |

### Document Processing

| Component | Library | Purpose |
|-----------|---------|---------|
| **PPT Generation** | python-pptx | Create PowerPoint files |
| **PDF Parsing** | PyPDF2, pdfplumber | Extract PDF content |
| **Excel Parsing** | openpyxl, pandas | Process spreadsheets |
| **Word Generation** | python-docx | Create citation docs |

### Web & Search

| Component | Library | Purpose |
|-----------|---------|---------|
| **Web Scraping** | BeautifulSoup4, requests | Content extraction |
| **Image Search** | duckduckgo-search | No-API image sourcing |
| **Async HTTP** | aiohttp, httpx | Concurrent requests |

---

## 1.6 API Reference

### Base URL
```
http://localhost:8000
```

### Endpoints

#### 1. Generate Investment Teaser
```http
POST /api/v1/generate
Content-Type: multipart/form-data
```

**Parameters:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `files` | File[] | Yes | Company documents (PDF, Excel, MD) |
| `custom_prompt` | string | No | Focus area for analysis |
| `analysis_depth` | string | No | "standard" or "deep" |

**Response:**
```json
{
  "job_id": "abc123",
  "status": "processing",
  "message": "Generation started"
}
```

#### 2. Check Job Status
```http
GET /api/v1/status/{job_id}
```

**Response:**
```json
{
  "job_id": "abc123",
  "status": "processing",
  "progress": 45,
  "stage": "Generating content with AI...",
  "created_at": "2026-02-08T10:00:00Z"
}
```

#### 3. Download Results
```http
GET /api/v1/download/{job_id}?file_type=ppt
GET /api/v1/download/{job_id}?file_type=citation
```

#### 4. Real-time Progress (WebSocket)
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/progress/{job_id}');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(`Progress: ${data.progress}% - ${data.stage}`);
};
```

---

## 1.7 Output Specifications

### PowerPoint Structure

**Slide 1: Cover**
- Company codename (e.g., "Project Phoenix")
- Sector classification
- Kelp branding

**Slide 2: Business Overview**
- Key metrics (facilities, employees, clients, countries)
- Products & Solutions list
- Key Customers
- Industries Served
- Company Snapshot
- Certifications

**Slide 3: Financial Performance**
- Revenue/performance charts (native, editable)
- Growth drivers
- Key financial metrics
- Growth story callouts

**Slide 4: Investment Highlights**
- 5 compelling investment points
- Each with title + description
- Strategic positioning

### Citation Document
- Word document (.docx)
- Lists all data sources
- Maps claims to URLs/file references
- Includes confidence scores

---

# Part 2: Setup & Installation Guide

## 2.1 System Requirements

### Minimum Hardware

| Component | Requirement |
|-----------|-------------|
| **CPU** | Intel i5/AMD Ryzen 5 or better |
| **RAM** | 16 GB minimum, 32 GB recommended |
| **GPU** | NVIDIA GPU with 8GB+ VRAM (RTX 3070/4070) |
| **Storage** | 20 GB free space |
| **OS** | Windows 10/11, Linux (Ubuntu 20.04+), macOS |

### Recommended Hardware (for best performance)

| Component | Recommendation |
|-----------|----------------|
| **CPU** | Intel i7/AMD Ryzen 7+ |
| **RAM** | 32 GB |
| **GPU** | NVIDIA RTX 4070/4080 with 12GB+ VRAM |
| **Storage** | SSD with 50 GB free |

---

## 2.2 Pre-requisites

Before installation, ensure you have:

### 1. Python 3.10 or higher
```bash
# Check Python version
python --version

# Should output: Python 3.10.x or higher
```

Download from: https://www.python.org/downloads/

### 2. NVIDIA GPU Drivers (for GPU acceleration)
- Download from: https://www.nvidia.com/Download/index.aspx
- Verify installation:
```bash
nvidia-smi
```

### 3. CUDA Toolkit 11.8 or 12.x
- Download from: https://developer.nvidia.com/cuda-downloads
- Verify:
```bash
nvcc --version
```

### 4. Ollama (Local LLM Server)
Download and install Ollama:
- **Windows:** https://ollama.com/download/windows
- **macOS:** https://ollama.com/download/mac
- **Linux:** 
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 5. Git (optional, for cloning)
- Download from: https://git-scm.com/downloads

---

## 2.3 Installation Steps

### Step 1: Extract the Project

If you have the zip file:
```bash
# Extract to your desired location
unzip IITB-Hackathon-Submission.zip -d ~/kelp-project
cd ~/kelp-project/IITB-Hackathon
```

Or if cloning from Git:
```bash
git clone <repository-url>
cd IITB-Hackathon
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate

# Linux/macOS:
source venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
# Install all requirements
pip install -r requirements.txt
```

This installs 60+ packages including:
- PyTorch (for GPU AI)
- FastAPI (web server)
- python-pptx (PPT generation)
- transformers (AI models)
- And more...

**Note:** PyTorch installation may take several minutes and downloads ~2GB.

### Step 4: Install Janus Pro Model

Janus Pro 7B is the primary AI model. Install it via Ollama:

```bash
# Start Ollama service (if not running)
ollama serve

# In a new terminal, pull the model
ollama pull janus-pro:7b

# Alternative: If janus-pro not available, use:
ollama pull qwen2.5:7b
```

**Model sizes:**
- janus-pro:7b: ~4.5 GB
- qwen2.5:7b: ~4.5 GB

### Step 5: Verify GPU Setup

Test that PyTorch can access your GPU:

```python
# Run this in Python
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None'}")
```

Expected output:
```
CUDA available: True
GPU: NVIDIA GeForce RTX 4070
```

### Step 6: Create Output Directories

The application creates these automatically, but you can verify:

```bash
# Windows:
mkdir output\pptx
mkdir output\citations

# Linux/macOS:
mkdir -p output/pptx output/citations
```

---

## 2.4 Starting the Application

### Option A: Start via Command Line

```bash
# Navigate to project folder
cd IITB-Hackathon

# Ensure Ollama is running (separate terminal)
ollama serve

# Start the API server
cd api
python main.py
```

You should see:
```
Loading jobs from ...\jobs.json
INFO:     Started server process [12345]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### Option B: Start Both Services (Recommended)

**Terminal 1 - Ollama:**
```bash
ollama serve
```

**Terminal 2 - API Server:**
```bash
cd IITB-Hackathon/api
python main.py
```

### Access the Web Interface

Open your browser and go to:
```
http://localhost:8000
```

You should see the KELP landing page with the option to upload company data.

---

## 2.5 Testing the Setup

### Quick Test

1. Open http://localhost:8000 in your browser
2. Click "Get Started" or navigate to the upload page
3. Upload a sample markdown file from `Company Data/` folder
4. Click "Generate Teaser"
5. Watch real-time progress
6. Download the generated PPT

### Command Line Test

```bash
# From project root
cd IITB-Hackathon
python -c "from pipeline_v5_enhanced import PipelineV5Enhanced; print('Pipeline imported successfully!')"
```

### Test Specific Components

```bash
# Test Ollama connection
python -c "import ollama; print(ollama.list())"

# Test PPT generation
python -c "from pptx import Presentation; p = Presentation(); print('python-pptx working!')"

# Test image fetching
python -c "from duckduckgo_search import DDGS; print('DuckDuckGo search ready!')"
```

---

## 2.6 Troubleshooting

### Common Issues

#### 1. "CUDA not available" Error

**Cause:** PyTorch not detecting your GPU

**Solutions:**
```bash
# Reinstall PyTorch with CUDA support
pip uninstall torch
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

#### 2. "Connection refused" to Ollama

**Cause:** Ollama service not running

**Solution:**
```bash
# Start Ollama in a separate terminal
ollama serve

# Verify it's running
curl http://localhost:11434/api/version
```

#### 3. "Module not found" Errors

**Cause:** Dependencies not installed

**Solution:**
```bash
pip install -r requirements.txt --force-reinstall
```

#### 4. Slow Generation (5+ minutes)

**Causes:**
- CPU-only mode (no GPU)
- Model not loaded in GPU memory

**Solutions:**
- Ensure GPU is being used (check `nvidia-smi`)
- Pre-warm the model:
```bash
ollama run janus-pro:7b "hello"
```

#### 5. "Port 8000 already in use"

**Solution:**
```bash
# Kill existing process
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/macOS:
lsof -ti:8000 | xargs kill -9
```

#### 6. Images Not Loading in PPT

**Cause:** DuckDuckGo rate limiting or network issues

**Solution:**
- Wait a few minutes and retry
- Check internet connection
- Images will fall back to placeholders if unavailable

### Getting Help

If you encounter issues not covered here:

1. Check the console output for error messages
2. Verify all pre-requisites are installed
3. Ensure Ollama is running and models are downloaded
4. Check GPU memory usage with `nvidia-smi`

---

## Appendix: Quick Start Checklist

- [ ] Python 3.10+ installed
- [ ] NVIDIA GPU drivers installed
- [ ] CUDA toolkit installed
- [ ] Ollama installed and running
- [ ] `ollama pull janus-pro:7b` completed
- [ ] `pip install -r requirements.txt` completed
- [ ] `python api/main.py` started successfully
- [ ] http://localhost:8000 accessible in browser

---

**Document Version:** 2.0  
**Last Updated:** February 8, 2026  
**Maintainer:** KELP M&A Team
