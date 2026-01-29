"""API routes for the Region Classifier."""
import logging
import io
import asyncio
import pandas as pd
from fastapi import APIRouter, UploadFile, File, HTTPException

from models import (
    Account,
    EnrichmentData,
    FileUploadResponse,
    AnalysisRequest,
    ProgressResponse,
)
from services import DomainService, AIService, SAMScoreService
from services.cache_service import cache
from enrichment_service import enrich_company_data
from supabase_client import supabase
from config import settings

router = APIRouter(prefix="/api")

# Store analysis progress
analysis_progress = {}

# Service instances
ai_service = AIService()


@router.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Account Region Classifier API"}


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """Handle CSV/Excel file upload."""
    try:
        contents = await file.read()

        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        elif file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="File must be CSV or Excel format")

        columns = df.columns.tolist()
        preview = df.head(5).to_dict('records')
        accounts = df.to_dict('records')

        return FileUploadResponse(
            accounts=accounts,
            count=len(accounts),
            columns=columns,
            preview=preview
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


async def process_single_enrichment(
    account_data: dict,
    request: AnalysisRequest,
    semaphore: asyncio.Semaphore
) -> EnrichmentData:
    """Process a single account for enrichment."""
    # Apply field mapping
    mapped_data = _apply_field_mapping(account_data, request.field_mapping)

    name = str(mapped_data.get('name', '')).strip()
    url = str(mapped_data.get('url', '')).strip() if mapped_data.get('url') else None

    if not name and not url:
        raise ValueError("Must provide either company name or URL")

    if not name:
        name = "Unknown"

    # Check cache
    cache_key = cache.create_key(name, url, request.methods, 'enrichment')
    if cache.has(cache_key):
        logging.info(f"Cache hit for enrichment: {name}")
        return cache.get(cache_key)

    async with semaphore:
        # Get web research context if needed
        web_research_context = ""
        if any(m.endswith('_research') for m in request.methods):
            web_research_context = await ai_service._get_web_research_context(mapped_data)

        # Determine provider
        provider, model, method_name = _get_enrichment_provider(request.methods)

        # Perform enrichment
        enriched_data = await enrich_company_data(
            mapped_data,
            provider,
            model,
            request.enrichment_fields or [],
            web_research_context
        )

        # Calculate SAM score
        sam_score, breakdown, confidence = SAMScoreService.calculate(enriched_data)

        enrichment = EnrichmentData(
            name=name,
            url=url,
            **enriched_data,
            method_used=method_name,
            sam_score=sam_score,
            sam_score_breakdown=breakdown,
            data_confidence=confidence
        )

        # Store in Supabase
        _store_enrichment(enrichment)

        # Cache result
        cache.set(cache_key, enrichment)

        return enrichment


async def process_single_account(
    account_data: dict,
    request: AnalysisRequest,
    semaphore: asyncio.Semaphore
) -> Account:
    """Process a single account for classification."""
    # Apply field mapping
    mapped_data = _apply_field_mapping(account_data, request.field_mapping)

    name = str(mapped_data.get('name', 'Unknown'))
    url = str(mapped_data.get('url', '')) if mapped_data.get('url') else None

    # Check cache
    cache_key = cache.create_key(name, url, request.methods, request.analysis_depth)
    if cache.has(cache_key):
        logging.info(f"Cache hit for {name}")
        return cache.get(cache_key)

    async with semaphore:
        account = Account(
            name=str(mapped_data.get('name', 'Unknown')),
            url=str(mapped_data.get('url', '')) if mapped_data.get('url') else None,
            domain=str(mapped_data.get('domain', '')) if mapped_data.get('domain') else None,
            headquarters=str(mapped_data.get('headquarters', '')) if mapped_data.get('headquarters') else None,
            employees=str(mapped_data.get('employees', '')) if mapped_data.get('employees') else None
        )

        # Determine analysis method and execute
        region, short_just, detailed_just, confidence, method_name = await _classify_account(
            mapped_data, request
        )

        account.region = region
        account.short_justification = short_just
        account.justification = detailed_just
        account.confidence = confidence
        account.method_used = method_name

        # Store in Supabase
        _store_account(account)

        # Cache result
        cache.set(cache_key, account)

        return account


async def _classify_account(mapped_data: dict, request: AnalysisRequest):
    """Classify an account based on the selected method."""
    methods = request.methods
    depth = request.analysis_depth

    # Check for web research methods first
    for method in ['ai_claude_research', 'ai_openai_research', 'ai_gemini_research']:
        if method in methods:
            config = AIService.get_model_config(method)
            if config:
                provider, model, method_name = config
                region, short_just, detailed_just, confidence = await ai_service.analyze(
                    mapped_data, provider, model, depth, use_web_research=True
                )
                return region, short_just, detailed_just, confidence, method_name

    # Check for AI methods without web research
    for method in ['ai_claude', 'ai_gemini', 'ai_openai']:
        if method in methods:
            config = AIService.get_model_config(method)
            if config:
                provider, model, method_name = config
                region, short_just, detailed_just, confidence = await ai_service.analyze(
                    mapped_data, provider, model, depth, use_smart_domain_check=True
                )
                return region, short_just, detailed_just, confidence, method_name

    # Fallback to domain analysis
    if "domain" in methods:
        region, short_just, detailed_just, confidence = DomainService.analyze(mapped_data.get('url'))
        return region, short_just, detailed_just, confidence, "Domain Analysis"

    return "Unknown", "No method selected", "No analysis method was selected", "Low", "None"


def _get_enrichment_provider(methods: list):
    """Get the provider configuration for enrichment."""
    if "ai_claude" in methods or "ai_claude_research" in methods:
        return "anthropic", "claude-3-5-sonnet-20241022", "AI Enrichment (Claude)"
    elif "ai_openai" in methods or "ai_openai_research" in methods:
        return "openai", "gpt-4o", "AI Enrichment (ChatGPT)"
    else:
        return "gemini", "gemini-2.0-flash-exp", "AI Enrichment (Gemini)"


def _apply_field_mapping(account_data: dict, field_mapping) -> dict:
    """Apply field mapping to account data."""
    if not field_mapping:
        return account_data

    mapped_data = {}
    fm = field_mapping

    if fm.name:
        mapped_data['name'] = account_data.get(fm.name, '')
    if fm.url:
        mapped_data['url'] = account_data.get(fm.url, '')
    if fm.domain:
        mapped_data['domain'] = account_data.get(fm.domain)
    if fm.headquarters:
        mapped_data['headquarters'] = account_data.get(fm.headquarters)
    if fm.employees:
        mapped_data['employees'] = account_data.get(fm.employees)

    return mapped_data if mapped_data else account_data


def _store_account(account: Account):
    """Store account in Supabase."""
    try:
        doc = account.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        supabase.table('accounts').insert(doc).execute()
    except Exception as e:
        logging.error(f"Error inserting account to Supabase: {str(e)}")


def _store_enrichment(enrichment: EnrichmentData):
    """Store enrichment data in Supabase."""
    try:
        doc = enrichment.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        result = supabase.table('enrichment_data').insert(doc).execute()
        logging.info(f"Inserted enrichment for {enrichment.name} - SAM Score: {enrichment.sam_score}")
    except Exception as e:
        logging.error(f"Error inserting enrichment to Supabase: {str(e)}")


@router.post("/analyze")
async def analyze_accounts(request: AnalysisRequest):
    """Analyze or enrich accounts."""
    import uuid

    total = len(request.accounts)
    job_id = str(uuid.uuid4())

    max_concurrent = settings.MAX_CONCURRENT_REQUESTS
    semaphore = asyncio.Semaphore(max_concurrent)

    if request.mode == "enrichment":
        process_function = process_single_enrichment
    else:
        process_function = process_single_account

    results = []
    for account_data in request.accounts:
        try:
            result = await process_function(account_data, request, semaphore)
            results.append(result)
        except Exception as e:
            logging.error(f"Error processing account: {str(e)}")

    return {
        "results": results,
        "total_processed": len(results),
        "job_id": job_id,
        "mode": request.mode
    }


@router.get("/progress/{job_id}", response_model=ProgressResponse)
async def get_progress(job_id: str):
    """Get analysis progress."""
    if job_id not in analysis_progress:
        raise HTTPException(status_code=404, detail="Job not found")

    progress = analysis_progress[job_id]
    return ProgressResponse(
        job_id=job_id,
        status=progress["status"],
        processed=progress["processed"],
        total=progress["total"],
        percentage=progress["percentage"],
        message=progress["message"]
    )


@router.get("/results")
async def get_results(mode: str = "classification"):
    """Get all results from database."""
    from datetime import datetime

    if mode == "enrichment":
        response = supabase.table('enrichment_data').select('*').execute()
    else:
        response = supabase.table('accounts').select('*').execute()

    results = response.data

    for item in results:
        if isinstance(item.get('created_at'), str):
            item['created_at'] = datetime.fromisoformat(item['created_at'])

    return results


@router.delete("/results")
async def clear_results(mode: str = "classification"):
    """Clear all results from database."""
    if mode == "enrichment":
        supabase.table('enrichment_data').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
    else:
        supabase.table('accounts').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
    return {"message": "Results cleared", "mode": mode}


@router.get("/cache/stats")
async def get_cache_stats():
    """Get cache statistics."""
    return cache.stats()


@router.delete("/cache")
async def clear_cache():
    """Clear analysis cache."""
    count = cache.clear()
    return {"message": f"Cache cleared. Removed {count} entries."}
