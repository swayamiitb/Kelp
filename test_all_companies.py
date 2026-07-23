"""Test all 5 company data packs through the pipeline"""
import asyncio
import sys
import time
sys.path.insert(0, '.')

from pipeline_v5_enhanced import PipelineV5Enhanced

async def test_all_companies():
    # All test companies based on folder names
    companies = [
        'automotive-kalyani-forge',
        'electronics-centum',
        'entertainment-connplex',
        'logistics-gati',
        'pharma-ind-swift',
        'technology-ksolves',
    ]
    
    results = []
    pipeline = PipelineV5Enhanced(verbose=True)
    
    for company in companies:
        print(f"\n{'='*60}")
        print(f"TESTING: {company}")
        print('='*60)
        
        start = time.time()
        try:
            result = await pipeline.process_company(company)
            results.append({
                'company': company,
                'success': result.success,
                'sector': result.sector,
                'ppt_path': result.ppt_path,
                'images': result.images_added,
                'time': result.processing_time,
                'error': result.error
            })
        except Exception as e:
            results.append({
                'company': company,
                'success': False,
                'sector': 'N/A',
                'ppt_path': '',
                'images': 0,
                'time': time.time() - start,
                'error': str(e)
            })
    
    # Summary
    print("\n" + "="*70)
    print("TEST RESULTS SUMMARY")
    print("="*70)
    
    success_count = sum(1 for r in results if r['success'])
    print(f"\nTotal: {len(results)} | Success: {success_count} | Failed: {len(results) - success_count}")
    print()
    
    for r in results:
        status = "✅" if r['success'] else "❌"
        print(f"{status} {r['company'][:25]:<25} | {r['sector'][:30]:<30} | {r['images']}img | {r['time']:.1f}s")
        if r['error']:
            print(f"   Error: {r['error'][:60]}")
    
    print("\n" + "="*70)
    
    return results

if __name__ == "__main__":
    results = asyncio.run(test_all_companies())
