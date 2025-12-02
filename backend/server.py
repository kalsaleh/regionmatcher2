from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
import pandas as pd
import io
import asyncio
from web_research_service import WebResearchService
from enrichment_service import enrich_company_data
from llm_helper import call_llm
from supabase_client import supabase

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / '.env')

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Store analysis progress
analysis_progress = {}

# Cache for analyzed companies (in-memory cache)
analysis_cache = {}

# Web research service instance
web_research_service = WebResearchService()


# Define Models
class Account(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: Optional[str] = None
    domain: Optional[str] = None
    headquarters: Optional[str] = None
    employees: Optional[str] = None
    region: Optional[str] = None
    short_justification: Optional[str] = None
    justification: Optional[str] = None
    method_used: Optional[str] = None
    confidence: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EnrichmentData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: Optional[str] = None
    founding_date: Optional[str] = None
    founding_country: Optional[str] = None
    headquarters: Optional[str] = None
    hq_country: Optional[str] = None
    description: Optional[str] = None
    employee_count: Optional[str] = None
    employee_range: Optional[str] = None
    funding_data: Optional[str] = None
    funding_stage: Optional[str] = None
    revenue: Optional[str] = None
    revenue_range: Optional[str] = None
    business_type: Optional[str] = None
    revenue_model: Optional[str] = None
    stage: Optional[str] = None
    method_used: Optional[str] = None
    sam_score: Optional[float] = None
    sam_score_breakdown: Optional[Dict] = None
    data_confidence: Optional[float] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FileUploadResponse(BaseModel):
    accounts: List[dict]
    count: int
    columns: List[str]
    preview: List[dict]

class FieldMapping(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    domain: Optional[str] = None
    headquarters: Optional[str] = None
    employees: Optional[str] = None

class AnalysisRequest(BaseModel):
    accounts: List[dict]
    methods: List[str]
    analysis_depth: str
    field_mapping: Optional[FieldMapping] = None
    mode: str = "classification"
    enrichment_fields: Optional[List[str]] = None

class ProgressResponse(BaseModel):
    job_id: str
    status: str
    processed: int
    total: int
    percentage: float
    message: str


def analyze_domain(url: Optional[str]) -> tuple:
    """Simple domain-based region detection"""
    if not url:
        return "Unknown", "No URL provided", "Domain analysis: No URL available for analysis", "Low"

    url_lower = url.lower()

    # EMEA domains
    emea_tlds = ['.eu', '.uk', '.de', '.fr', '.it', '.es', '.nl', '.be', '.ch', '.at', '.se', '.no', '.dk', '.fi', '.pl', '.cz', '.ie', '.pt', '.gr', '.hu', '.ro', '.ae', '.sa', '.za']
    # APAC domains
    apac_tlds = ['.jp', '.cn', '.au', '.sg', '.in', '.kr', '.nz', '.my', '.th', '.id', '.ph', '.vn', '.hk', '.tw', '.bd', '.pk', '.lk']
    # AMER domains
    amer_tlds = ['.us', '.ca', '.mx', '.br', '.ar', '.cl']

    for tld in emea_tlds:
        if tld in url_lower:
            return "EMEA", f"Domain {tld} indicates EMEA region", f"Domain analysis: URL contains '{tld}' which is commonly associated with EMEA region", "High"

    for tld in apac_tlds:
        if tld in url_lower:
            return "APAC", f"Domain {tld} indicates APAC region", f"Domain analysis: URL contains '{tld}' which is commonly associated with APAC region", "High"

    for tld in amer_tlds:
        if tld in url_lower:
            return "AMER", f"Domain {tld} indicates AMER region", f"Domain analysis: URL contains '{tld}' which is commonly associated with AMER region", "High"

    if '.com' in url_lower:
        return "AMER", "Generic .com domain, likely AMER", "Domain analysis: .com domain, typically indicates AMER region but requires deeper analysis for confirmation", "Medium"

    return "Unknown", "Unable to determine from domain", "Domain analysis: Unable to determine region from domain extension.", "Low"


def calculate_sam_score(enrichment_data: dict) -> tuple:
    """Calculate SAM Score based on enriched data"""

    def extract_midpoint(range_str):
        if not range_str or range_str == 'Unknown':
            return 0
        import re
        numbers = re.findall(r'[\d,]+', str(range_str).replace(',', ''))
        if len(numbers) >= 2:
            return (float(numbers[0]) + float(numbers[1])) / 2
        elif len(numbers) == 1:
            return float(numbers[0])
        return 0

    def normalize(value, max_val, min_val=0):
        if max_val == min_val:
            return 0
        return min(max(((value - min_val) / (max_val - min_val)), 0), 1)

    def has_tech_keywords(description):
        if not description or description == 'Unknown':
            return 0
        desc_lower = description.lower()
        keywords = ['api', 'platform', 'cloud', 'developer', 'saas', 'infrastructure',
                   'kubernetes', 'serverless', 'microservice', 'integration']
        matches = sum(1 for kw in keywords if kw in desc_lower)
        return min(matches / 3, 1.0)

    fields_present = 0
    total_fields = 8

    # SCALE (40% weight)
    revenue_range = enrichment_data.get('revenue_range', '')
    revenue_score = 0
    if revenue_range and revenue_range != 'Unknown':
        fields_present += 1
        revenue_mid = extract_midpoint(revenue_range)
        revenue_score = normalize(revenue_mid / 1_000_000, 100)

    funding_stage = enrichment_data.get('funding_stage', '')
    funding_score = 0
    if funding_stage and funding_stage != 'Unknown':
        fields_present += 1
        stage_scores = {
            'Seed': 0.8, 'Pre-Seed': 0.7,
            'Series A': 1.0, 'Series B': 1.0, 'Series C': 1.0,
            'Series D': 0.7, 'Series E': 0.6, 'Series F': 0.5,
            'IPO': 0.4, 'Acquired': 0.3, 'Bootstrapped': 0.5
        }
        for stage_key, score in stage_scores.items():
            if stage_key.lower() in funding_stage.lower():
                funding_score = score
                break

    employee_range = enrichment_data.get('employee_range', '')
    employee_score = 0
    if employee_range and employee_range != 'Unknown':
        fields_present += 1
        employee_mid = extract_midpoint(employee_range)
        employee_score = normalize(employee_mid, 5000)

    scale = 0.50 * revenue_score + 0.30 * funding_score + 0.20 * employee_score

    # DEV INTENSITY (35% weight)
    business_type = enrichment_data.get('business_type', '')
    business_type_score = 0
    if business_type and business_type != 'Unknown':
        fields_present += 1
        if 'Digital Native' in business_type:
            business_type_score = 1.0
        elif 'Digitally Transformed' in business_type:
            business_type_score = 0.6
        elif 'Traditional' in business_type:
            business_type_score = 0.3

    revenue_model = enrichment_data.get('revenue_model', '')
    revenue_model_score = 0
    if revenue_model and revenue_model != 'Unknown':
        fields_present += 1
        model_lower = revenue_model.lower()
        if any(x in model_lower for x in ['saas', 'subscription', 'api', 'platform']):
            revenue_model_score = 1.0
        elif 'b2b' in model_lower:
            revenue_model_score = 0.7
        else:
            revenue_model_score = 0.4

    description = enrichment_data.get('description', '')
    tech_keywords_score = has_tech_keywords(description)
    if description and description != 'Unknown':
        fields_present += 1

    dev_intensity = 0.50 * business_type_score + 0.30 * revenue_model_score + 0.20 * tech_keywords_score

    # GROWTH (25% weight)
    stage = enrichment_data.get('stage', '')
    stage_score = 0
    if stage and stage != 'Unknown':
        fields_present += 1
        if 'Startup' in stage:
            stage_score = 1.0
        elif 'Growth' in stage:
            stage_score = 0.7
        elif 'Established' in stage:
            stage_score = 0.4

    growth = 0.60 * stage_score + 0.40 * funding_score

    # FINAL SCORE
    sam_score = 100 * (0.40 * scale + 0.35 * dev_intensity + 0.25 * growth)
    confidence = fields_present / total_fields

    breakdown = {
        'scale': round(scale * 100, 1),
        'scale_components': {
            'revenue': round(revenue_score * 100, 1),
            'funding': round(funding_score * 100, 1),
            'employees': round(employee_score * 100, 1)
        },
        'dev_intensity': round(dev_intensity * 100, 1),
        'dev_intensity_components': {
            'business_type': round(business_type_score * 100, 1),
            'revenue_model': round(revenue_model_score * 100, 1),
            'tech_keywords': round(tech_keywords_score * 100, 1)
        },
        'growth': round(growth * 100, 1),
        'growth_components': {
            'stage': round(stage_score * 100, 1),
            'funding_momentum': round(funding_score * 100, 1)
        }
    }

    return round(sam_score, 1), breakdown, round(confidence, 2)


async def analyze_with_ai(account_data: dict, model_provider: str, model_name: str, depth: str, use_smart_domain_check: bool = False, use_web_research: bool = False) -> tuple:
    """AI-powered region analysis"""

    if use_smart_domain_check and depth == "light" and account_data.get('url'):
        region, short, detailed, confidence = analyze_domain(account_data.get('url'))
        if confidence == "High":
            logging.info(f"Smart mode: Using domain-only for {account_data.get('name')}")
            return region, short, detailed, confidence

    # Web research
    web_research_context = ""
    if use_web_research:
        try:
            research_data = await web_research_service.research_company(
                url=account_data.get('url'),
                company_name=account_data.get('name')
            )
            web_research_context = web_research_service.format_research_for_ai(
                research_data,
                account_data.get('name'),
                account_data.get('url')
            )
        except Exception as e:
            logging.error(f"Web research failed: {str(e)}")

    # Build context
    context_parts = []
    if account_data.get('name'):
        context_parts.append(f"Company Name: {account_data['name']}")
    if account_data.get('url'):
        context_parts.append(f"Company URL: {account_data['url']}")
    if account_data.get('domain'):
        context_parts.append(f"Domain: {account_data['domain']}")
    if account_data.get('headquarters'):
        context_parts.append(f"Headquarters: {account_data['headquarters']}")
    if account_data.get('employees'):
        context_parts.append(f"Number of Employees: {account_data['employees']}")

    context = "\n".join(context_parts)
    if web_research_context:
        context += web_research_context

    depth_prompts = {
        "light": "Based on the provided information, quickly determine if this company is based in EMEA, AMER, or APAC.",
        "medium": "Analyze the provided company information to determine if this company is based in EMEA, AMER, or APAC.",
        "deep": "Perform a comprehensive analysis of this company to determine if it is based in EMEA, AMER, or APAC."
    }

    prompt = f"""{depth_prompts[depth]}

{context}

Provide your response in the following format:
REGION: [EMEA/AMER/APAC]
CONFIDENCE: [High/Medium/Low]
SHORT_JUSTIFICATION: [1-2 sentence summary]
DETAILED_JUSTIFICATION: [Comprehensive explanation]
"""

    try:
        response = await call_llm(
            model_provider,
            model_name,
            prompt,
            system_message="You are an expert business analyst specializing in company geographical classification."
        )

        # Parse response
        region = "Unknown"
        confidence = "Medium"
        short_justification = "Analysis completed"
        detailed_justification = response

        lines = response.split('\n')
        for i, line in enumerate(lines):
            if 'REGION:' in line:
                region = line.split('REGION:')[1].strip().upper()
                if region not in ['EMEA', 'AMER', 'APAC']:
                    region = 'AMER'
            elif 'CONFIDENCE:' in line:
                confidence = line.split('CONFIDENCE:')[1].strip()
            elif 'SHORT_JUSTIFICATION:' in line:
                short_justification = line.split('SHORT_JUSTIFICATION:')[1].strip()
            elif 'DETAILED_JUSTIFICATION:' in line:
                detailed_justification = '\n'.join(lines[i+1:]).strip()
                if not detailed_justification:
                    detailed_justification = line.split('DETAILED_JUSTIFICATION:')[1].strip()

        return region, short_justification, detailed_justification, confidence

    except Exception as e:
        logging.error(f"AI analysis error: {str(e)}")
        return "Unknown", "Analysis failed", f"AI analysis failed: {str(e)}", "Low"


@api_router.post("/upload", response_model=FileUploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """Handle CSV/Excel file upload"""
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
async def process_single_enrichment(account_data: dict, request: AnalysisRequest, semaphore: asyncio.Semaphore) -> EnrichmentData:
    """Process a single account for enrichment"""
    
    mapped_data = {}
    if request.field_mapping:
        fm = request.field_mapping
        if fm.name:
            mapped_data['name'] = account_data.get(fm.name, '')
        if fm.url:
            mapped_data['url'] = account_data.get(fm.url, '')
    else:
        mapped_data = account_data
    
    name = str(mapped_data.get('name', '')).strip()
    url = str(mapped_data.get('url', '')).strip() if mapped_data.get('url') else None
    
    if not name and not url:
        raise ValueError("Must provide either company name or URL")
    
    if not name:
        name = "Unknown"
    
    method_key = '_'.join(sorted(request.methods))
    cache_key = (name.lower(), url.lower() if url else '', method_key, 'enrichment')
    
    if cache_key in analysis_cache:
        logging.info(f"Cache hit for enrichment: {name}")
        return analysis_cache[cache_key]
    
    async with semaphore:
        web_research_context = ""
        if "ai_claude_research" in request.methods or "ai_gemini_research" in request.methods or "ai_openai_research" in request.methods:
            try:
                research_data = await web_research_service.research_company(
                    url=mapped_data.get('url'),
                    company_name=mapped_data.get('name')
                )
                web_research_context = web_research_service.format_research_for_ai(
                    research_data,
                    mapped_data.get('name'),
                    mapped_data.get('url')
                )
            except Exception as e:
                logging.error(f"Web research failed: {str(e)}")
        
        if "ai_claude" in request.methods or "ai_claude_research" in request.methods:
            provider = "anthropic"
            model = "claude-3-5-sonnet-20241022"
            method_name = "AI Enrichment (Claude)"
        elif "ai_openai" in request.methods or "ai_openai_research" in request.methods:
            provider = "openai"
            model = "gpt-4o"
            method_name = "AI Enrichment (ChatGPT)"
        else:
            provider = "gemini"
            model = "gemini-2.0-flash-exp"
            method_name = "AI Enrichment (Gemini)"
        
        enriched_data = await enrich_company_data(
            mapped_data,
            provider,
            model,
            request.enrichment_fields or [],
            web_research_context
        )
        
        sam_score, breakdown, confidence = calculate_sam_score(enriched_data)
        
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
        doc = enrichment.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        
        try:
            result = supabase.table('enrichment_data').insert(doc).execute()
            logging.info(f"Inserted enrichment for {name} - SAM Score: {sam_score}")
        except Exception as e:
            logging.error(f"Error inserting to Supabase: {str(e)}")
        
        analysis_cache[cache_key] = enrichment
        
        return enrichment


async def process_single_account(account_data: dict, request: AnalysisRequest, semaphore: asyncio.Semaphore) -> Account:
    """Process a single account"""
    
    mapped_data = {}
    if request.field_mapping:
        fm = request.field_mapping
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
    else:
        mapped_data = account_data
    
    name = str(mapped_data.get('name', 'Unknown'))
    url = str(mapped_data.get('url', '')) if mapped_data.get('url') else None
    method_key = '_'.join(sorted(request.methods))
    cache_key = (name.lower(), url.lower() if url else '', method_key, request.analysis_depth)
    
    if cache_key in analysis_cache:
        logging.info(f"Cache hit for {name}")
        return analysis_cache[cache_key]
    
    async with semaphore:
        account = Account(
            name=str(mapped_data.get('name', 'Unknown')),
            url=str(mapped_data.get('url', '')) if mapped_data.get('url') else None,
            domain=str(mapped_data.get('domain', '')) if mapped_data.get('domain') else None,
            headquarters=str(mapped_data.get('headquarters', '')) if mapped_data.get('headquarters') else None,
            employees=str(mapped_data.get('employees', '')) if mapped_data.get('employees') else None
        )
        
        if "ai_claude_research" in request.methods or "ai_gemini_research" in request.methods or "ai_openai_research" in request.methods:
            use_web = True
            if "ai_claude_research" in request.methods:
                provider = "anthropic"
                model = "claude-3-5-sonnet-20241022"
                method_name = "AI Analysis with Web Research (Claude)"
            elif "ai_openai_research" in request.methods:
                provider = "openai"
                model = "gpt-4o"
                method_name = "AI Analysis with Web Research (ChatGPT)"
            else:
                provider = "gemini"
                model = "gemini-2.0-flash-exp"
                method_name = "AI Analysis with Web Research (Gemini)"
            
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data, provider, model, request.analysis_depth, use_web_research=use_web
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = method_name
            
        elif "ai_claude" in request.methods:
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data, "anthropic", "claude-3-5-sonnet-20241022", request.analysis_depth, use_smart_domain_check=True
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "AI Analysis (Claude)"
            
        elif "ai_gemini" in request.methods:
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data, "gemini", "gemini-2.0-flash-exp", request.analysis_depth, use_smart_domain_check=True
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "AI Analysis (Gemini)"

        elif "ai_openai" in request.methods:
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data, "openai", "gpt-4o", request.analysis_depth, use_smart_domain_check=True
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "AI Analysis (ChatGPT)"

        elif "domain" in request.methods:
            region, short_just, detailed_just, confidence = analyze_domain(account.url)
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "Domain Analysis"
        
        # Store in Supabase
        doc = account.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        
        try:
            result = supabase.table('accounts').insert(doc).execute()
        except Exception as e:
            logging.error(f"Error inserting to Supabase: {str(e)}")
        
        analysis_cache[cache_key] = account
        
        return account


@api_router.post("/analyze")
async def analyze_accounts(request: AnalysisRequest):
    """Analyze or enrich accounts"""
    
    total = len(request.accounts)
    job_id = str(uuid.uuid4())
    
    max_concurrent = 12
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


@api_router.get("/progress/{job_id}", response_model=ProgressResponse)
async def get_progress(job_id: str):
    """Get progress"""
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


@api_router.get("/results")
async def get_results(mode: str = "classification"):
    """Get all results"""
    
    if mode == "enrichment":
        response = supabase.table('enrichment_data').select('*').execute()
        results = response.data
    else:
        response = supabase.table('accounts').select('*').execute()
        results = response.data
    
    for item in results:
        if isinstance(item.get('created_at'), str):
            item['created_at'] = datetime.fromisoformat(item['created_at'])
    
    return results


@api_router.delete("/results")
async def clear_results(mode: str = "classification"):
    """Clear all results"""
    if mode == "enrichment":
        supabase.table('enrichment_data').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
    else:
        supabase.table('accounts').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
    return {"message": "Results cleared", "mode": mode}


@api_router.get("/cache/stats")
async def get_cache_stats():
    """Get cache statistics"""
    return {
        "cached_entries": len(analysis_cache),
        "message": f"Cache contains {len(analysis_cache)} analyzed companies"
    }


@api_router.delete("/cache")
async def clear_cache():
    """Clear analysis cache"""
    count = len(analysis_cache)
    analysis_cache.clear()
    return {"message": f"Cache cleared. Removed {count} entries."}


@api_router.get("/")
async def root():
    return {"message": "Account Region Classifier API"}


# Include router and middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=['*'],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
