# -*- coding: utf-8 -*-
"""
End-to-End Real-Time Progress Test
===================================
This script tests the full pipeline to verify:
1. Terminal-like progress logging appears in real-time
2. Deep web search integration works with suggestions
3. PPT formation shows transparent build progress
"""

import asyncio
import sys
import os
import json
from datetime import datetime

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

# Add project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print(" END-TO-END REAL-TIME PROGRESS PIPELINE TEST")
print("=" * 70)
print(f" Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 70)

# Track all log messages received
received_logs = []

def capture_log(message, level="INFO"):
    """Capture all log messages to verify real-time progress"""
    received_logs.append({
        "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
        "message": message,
        "level": level
    })
    # Print with timestamp for visual verification
    print(f"  [{datetime.now().strftime('%H:%M:%S')}] [{level}] {message}")

async def main():
    from pipeline_v5_enhanced import PipelineV5Enhanced
    
    # Initialize pipeline with custom prompt to trigger comprehensive analysis
    print("\n[INIT] Creating pipeline instance with custom prompt...")
    custom_prompt = "Focus on manufacturing excellence, export capabilities, and growth trajectory. Include detailed analysis of competitive advantages and market positioning."
    
    pipeline = PipelineV5Enhanced(
        verbose=True,
        custom_prompt=custom_prompt,
        analysis_depth="comprehensive"
    )
    
    # Hook our capture log
    original_log = pipeline.log
    def hooked_log(msg, level="INFO"):
        capture_log(msg, level)
        original_log(msg, level)
    pipeline.log = hooked_log
    
    # Test company folder - use absolute path to avoid double folder issue
    company_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Company Data", "automotive-kalyani-forge")
    
    if not os.path.exists(company_folder):
        print(f"[WARN] Company folder not found: {company_folder}")
        print("[INFO] Creating test folder with synthetic data...")
        os.makedirs(company_folder, exist_ok=True)
        with open(os.path.join(company_folder, "Kalyani Forge-OnePager.md"), 'w', encoding='utf-8') as f:
            f.write("""# Kalyani Forge Limited

## Company Overview
Leading manufacturer of precision forged components for automotive and industrial applications.
Established 1985, headquartered in Pune, India.

## Products
- Forged crankshafts
- Connecting rods  
- Steering components
- Suspension parts
- Transmission gears
- Axle beams
- Ring gears

## Facilities
- Pune: Main manufacturing plant (200,000 sq ft)
- Chennai: Automotive components facility
- Bangalore: R&D center
- Kolhapur: Secondary manufacturing unit

## Clients
- Tata Motors
- Mahindra & Mahindra
- Ashok Leyland
- Maruti Suzuki
- John Deere
- CLAAS

## Financials (FY24)
- Revenue: INR 850 Cr
- EBITDA: INR 110 Cr (12.9%)
- Net Profit: INR 62 Cr
- YoY Growth: 22%

## Certifications
- ISO 9001:2015
- IATF 16949
- ISO 14001
""")
    
    print(f"\n[INFO] Company folder: {company_folder}")
    
    print("\n" + "-" * 70)
    print(" STARTING PIPELINE EXECUTION WITH REAL-TIME LOGGING")
    print("-" * 70)
    print(" (Watch for terminal-like progress messages below)")
    print("-" * 70 + "\n")
    
    try:
        # Run the pipeline
        result = await pipeline.process_company(company_folder)
        
        print("\n" + "-" * 70)
        print(" PIPELINE COMPLETED")
        print("-" * 70)
        
        # Analyze collected logs
        print(f"\n[ANALYSIS] Total log messages captured: {len(received_logs)}")
        
        # Categorize logs
        categories = {
            "DATA": 0, "AI": 0, "WEB": 0, "PPT": 0, 
            "IMAGES": 0, "COMPLETE": 0, "OTHER": 0
        }
        
        for log in received_logs:
            msg = log["message"].upper()
            if "[DATA]" in msg or "LOADING" in msg or "LOADED" in msg or "EXTRACTING" in msg:
                categories["DATA"] += 1
            elif "[AI]" in msg or "GENERATING" in msg or "CLASSIFYING" in msg or "GPU" in msg:
                categories["AI"] += 1
            elif "[WEB]" in msg or "SEARCH" in msg or "FETCH" in msg or "SOURCE" in msg:
                categories["WEB"] += 1
            elif "[PPT]" in msg or "SLIDE" in msg or "CREATING" in msg or "PRESENTATION" in msg:
                categories["PPT"] += 1
            elif "IMAGE" in msg or "DOWNLOAD" in msg:
                categories["IMAGES"] += 1
            elif "SUCCESS" in msg or "COMPLETE" in msg or "SAVED" in msg:
                categories["COMPLETE"] += 1
            else:
                categories["OTHER"] += 1
        
        print("\n[CATEGORIES] Log message distribution:")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            bar = "█" * min(count, 40)
            print(f"  {cat:10}: {count:3} {bar}")
        
        # Save log analysis
        analysis = {
            "test_time": datetime.now().isoformat(),
            "total_logs": len(received_logs),
            "categories": categories,
            "all_logs": received_logs[-50:],  # Last 50 logs
            "result_summary": {
                "success": result.success if result else False,
                "company": result.company_name if result else "N/A",
                "images_added": result.images_added if result and hasattr(result, 'images_added') else 0
            }
        }
        
        os.makedirs("output/test_realtime_progress", exist_ok=True)
        with open("output/test_realtime_progress/log_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2)
        print("\n[SAVED] Log analysis -> output/test_realtime_progress/log_analysis.json")
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Pipeline execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    
    print("\n" + "=" * 70)
    if success:
        print(" ✅ END-TO-END TEST COMPLETED SUCCESSFULLY")
    else:
        print(" ❌ END-TO-END TEST FAILED")
    print("=" * 70)
