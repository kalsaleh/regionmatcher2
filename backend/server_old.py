from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
import pandas as pd
import io
from emergentintegrations.llm.chat import LlmChat, UserMessage
import asyncio
from web_research_service import WebResearchService
from enrichment_service import enrich_company_data

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix with increased max upload size
app = FastAPI()

# Increase max upload size to 100MB
app.router.default_response_class.max_age = 100 * 1024 * 1024

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Store analysis progress
analysis_progress = {}

# Cache for analyzed companies (in-memory cache)
# Key: (name, url, method, depth) -> Account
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
    # Enrichment fields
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
    business_type: Optional[str] = None  # Digital Native, Digitally Transformed, Traditional
    revenue_model: Optional[str] = None  # Subscription, B2B, Commission, Fees, etc.
    stage: Optional[str] = None  # Established, Growth, Startup
    method_used: Optional[str] = None
    # SAM Score fields
    sam_score: Optional[float] = None  # 0-100
    sam_score_breakdown: Optional[Dict] = None  # Detailed breakdown
    data_confidence: Optional[float] = None  # 0-1 based on data completeness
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
    mode: str = "classification"  # "classification" or "enrichment"
    enrichment_fields: Optional[List[str]] = None  # Which fields to enrich

class AnalysisProgress(BaseModel):
    processed: int
    total: int
    percentage: float

class AnalysisResponse(BaseModel):
    results: List[Account]
    total_processed: int
    job_id: Optional[str] = None
    
class ProgressResponse(BaseModel):
    job_id: str
    status: str  # "processing", "completed", "failed"
    processed: int
    total: int
    percentage: float
    message: str


def analyze_domain(url: Optional[str]) -> tuple:
    """Simple domain-based region detection"""
    if not url:
        return "Unknown", "No URL provided", "Domain analysis: No URL available for analysis", "Low"
    
    url_lower = url.lower()
    
    # EMEA domains (clear European, Middle East, African TLDs)
    emea_tlds = ['.eu', '.uk', '.de', '.fr', '.it', '.es', '.nl', '.be', '.ch', '.at', '.se', '.no', '.dk', '.fi', '.pl', '.cz', '.ie', '.pt', '.gr', '.hu', '.ro', '.ae', '.sa', '.za']
    # APAC domains (clear Asia-Pacific TLDs)
    apac_tlds = ['.jp', '.cn', '.au', '.sg', '.in', '.kr', '.nz', '.my', '.th', '.id', '.ph', '.vn', '.hk', '.tw', '.bd', '.pk', '.lk']
    # AMER domains (clear Americas TLDs - excluding .co which is Colombia but widely used)
    amer_tlds = ['.us', '.ca', '.mx', '.br', '.ar', '.cl']
    
    for tld in emea_tlds:
        if tld in url_lower:
            short = f"Domain {tld} indicates EMEA region"
            detailed = f"Domain analysis: URL contains '{tld}' which is commonly associated with EMEA region"
            return "EMEA", short, detailed, "High"
    
    for tld in apac_tlds:
        if tld in url_lower:
            short = f"Domain {tld} indicates APAC region"
            detailed = f"Domain analysis: URL contains '{tld}' which is commonly associated with APAC region"
            return "APAC", short, detailed, "High"
    
    for tld in amer_tlds:
        if tld in url_lower:
            short = f"Domain {tld} indicates AMER region"
            detailed = f"Domain analysis: URL contains '{tld}' which is commonly associated with AMER region"
            return "AMER", short, detailed, "High"
    
    # Handle ambiguous TLDs with lower confidence
    if '.co' in url_lower and not any(tld in url_lower for tld in emea_tlds + apac_tlds + amer_tlds):
        return "Unknown", "Ambiguous .co domain", "Domain analysis: .co is globally used and doesn't reliably indicate region. Recommend AI analysis for accurate classification.", "Low"
    
    # Default to AMER for .com with medium confidence (not high)
    if '.com' in url_lower:
        return "AMER", "Generic .com domain, likely AMER", "Domain analysis: .com domain, typically indicates AMER region but requires deeper analysis for confirmation", "Medium"
    
    return "Unknown", "Unable to determine from domain", "Domain analysis: Unable to determine region from domain extension. Recommend using AI analysis with web research for accurate classification.", "Low"


def calculate_sam_score(enrichment_data: dict) -> tuple:
    """
    Calculate SAM (Strategic Account Management) Score based on enriched data
    
    Returns: (sam_score, breakdown, confidence)
    """
    
    # Helper: Extract numeric value from range strings
    def extract_midpoint(range_str):
        if not range_str or range_str == 'Unknown':
            return 0
        # Handle formats like "51-200", "$10M-$50M", "1001-5000"
        import re
        numbers = re.findall(r'[\d,]+', str(range_str).replace(',', ''))
        if len(numbers) >= 2:
            return (float(numbers[0]) + float(numbers[1])) / 2
        elif len(numbers) == 1:
            return float(numbers[0])
        return 0
    
    # Helper: Normalize value to 0-1 using simple scaling
    def normalize(value, max_val, min_val=0):
        if max_val == min_val:
            return 0
        return min(max(((value - min_val) / (max_val - min_val)), 0), 1)
    
    # Helper: Check for tech keywords in description
    def has_tech_keywords(description):
        if not description or description == 'Unknown':
            return 0
        desc_lower = description.lower()
        keywords = ['api', 'platform', 'cloud', 'developer', 'saas', 'infrastructure', 
                   'kubernetes', 'serverless', 'microservice', 'integration']
        matches = sum(1 for kw in keywords if kw in desc_lower)
        return min(matches / 3, 1.0)  # Normalize: 3+ keywords = 1.0
    
    # Track data completeness for confidence
    fields_present = 0
    total_fields = 8
    
    # === 1. SCALE (0-1) === 40% weight
    # Components: 50% Revenue, 30% Funding, 20% Employee
    
    # Revenue Range
    revenue_range = enrichment_data.get('revenue_range', '')
    revenue_score = 0
    if revenue_range and revenue_range != 'Unknown':
        fields_present += 1
        revenue_mid = extract_midpoint(revenue_range)
        # Normalize: $0-$100M range
        revenue_score = normalize(revenue_mid / 1_000_000, 100)
    
    # Funding Stage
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
    
    # Employee Range
    employee_range = enrichment_data.get('employee_range', '')
    employee_score = 0
    if employee_range and employee_range != 'Unknown':
        fields_present += 1
        employee_mid = extract_midpoint(employee_range)
        # Normalize: 0-5000 range
        employee_score = normalize(employee_mid, 5000)
    
    scale = 0.50 * revenue_score + 0.30 * funding_score + 0.20 * employee_score
    
    # === 2. DEV INTENSITY (0-1) === 35% weight
    # Components: 50% Business Type, 30% Revenue Model, 20% Tech Keywords
    
    # Business Type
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
    
    # Revenue Model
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
    
    # Tech Keywords in Description
    description = enrichment_data.get('description', '')
    tech_keywords_score = has_tech_keywords(description)
    if description and description != 'Unknown':
        fields_present += 1
    
    dev_intensity = 0.50 * business_type_score + 0.30 * revenue_model_score + 0.20 * tech_keywords_score
    
    # === 3. GROWTH (0-1) === 25% weight
    # Components: 60% Stage, 40% Funding Stage
    
    # Stage (Startup/Growth/Established)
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
    
    # Funding Stage (reuse from scale)
    funding_growth_score = funding_score  # Already calculated above
    
    growth = 0.60 * stage_score + 0.40 * funding_growth_score
    
    # === FINAL SCORE ===
    sam_score = 100 * (0.40 * scale + 0.35 * dev_intensity + 0.25 * growth)
    
    # Data confidence based on fields present
    confidence = fields_present / total_fields
    
    # Breakdown for display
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
            'funding_momentum': round(funding_growth_score * 100, 1)
        }
    }
    
    return round(sam_score, 1), breakdown, round(confidence, 2)


async def analyze_with_ai(account_data: dict, model_provider: str, model_name: str, depth: str, use_smart_domain_check: bool = False, use_web_research: bool = False) -> tuple:
    """AI-powered region analysis using LLM"""
    
    # Smart mode: ONLY use for Light analysis to save time
    # Medium and Deep always use full AI analysis
    if use_smart_domain_check and depth == "light" and account_data.get('url'):
        region, short, detailed, confidence = analyze_domain(account_data.get('url'))
        if confidence == "High":
            # Domain is obvious, skip AI for speed (Light mode only)
            logging.info(f"Smart mode: Using domain-only for {account_data.get('name')} (Light analysis)")
            return region, short, detailed, confidence
    
    # For Medium and Deep analysis, ALWAYS use AI even if domain seems obvious
    if depth in ["medium", "deep"]:
        logging.info(f"{depth.capitalize()} analysis requested - using full AI analysis for {account_data.get('name')}")
    
    # Perform web research if enabled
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
            logging.info(f"Web research completed for {account_data.get('name')}")
        except Exception as e:
            logging.error(f"Web research failed: {str(e)}")
    
    # Build context from available fields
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
    
    # Add web research context if available
    if web_research_context:
        context += web_research_context
    
    # Add employee count context for deep analysis
    employee_context = ""
    if depth == "deep" and account_data.get('employees'):
        employee_context = """
    
Regional Employee Count Patterns to Consider:
- AMER: US tech giants typically have 50k-500k+ employees (Apple, Google, Amazon, Microsoft)
- AMER: US Fortune 500 companies average 80k+ employees
- EMEA: European multinationals often have 100k-400k employees (Siemens, SAP, Deutsche Bank, Airbus)
- EMEA: UK/German large corps typically 50k-150k
- APAC: Japanese conglomerates frequently have 200k-400k employees (Toyota, Sony, Hitachi)
- APAC: Chinese tech companies range 50k-300k (Alibaba, Tencent, Huawei)
- APAC: Indian IT services firms often have 200k-600k employees (TCS, Infosys, Wipro)
- Startups (<500 employees): Region harder to determine, rely more on HQ and domain
- Mid-size (500-10k): Common across all regions
- Enterprise (10k-50k): Could be any region, use with other indicators
- Mega-corps (50k+): Check if employee count matches regional patterns above

Note: Employee count alone is NOT definitive but can validate other indicators or highlight inconsistencies."""

    depth_prompts = {
        "light": "Based on the provided information, quickly determine if this company is based in EMEA, AMER, or APAC.",
        "medium": "Analyze the provided company information. Consider common indicators like domain extension, company name patterns, headquarters location, and known company information to determine if this company is based in EMEA, AMER, or APAC.",
        "deep": f"Perform a comprehensive analysis of this company. Consider: 1) Domain extension and URL patterns, 2) Company name and any geographical indicators, 3) Headquarters location if provided, 4) Employee count and regional employment patterns, 5) Industry patterns and regional presence, 6) Any other relevant factors.{employee_context}\n\nDetermine if this company is based in EMEA (Europe, Middle East, Africa), AMER (Americas), or APAC (Asia-Pacific)."
    }
    
    prompt = f"""{depth_prompts[depth]}

{context}

Provide your response in the following format:
REGION: [EMEA/AMER/APAC]
CONFIDENCE: [High/Medium/Low]
SHORT_JUSTIFICATION: [1-2 sentence summary]
DETAILED_JUSTIFICATION: [Comprehensive explanation with specific details]
"""
    
    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"analysis_{uuid.uuid4()}",
            system_message="You are an expert business analyst specializing in company geographical classification."
        ).with_model(model_provider, model_name)
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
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
                # Get everything after this line
                detailed_justification = '\n'.join(lines[i+1:]).strip()
                if not detailed_justification:
                    detailed_justification = line.split('DETAILED_JUSTIFICATION:')[1].strip()
        
        return region, short_justification, detailed_justification, confidence
        
    except Exception as e:
        logging.error(f"AI analysis error: {str(e)}")
        return "Unknown", "Analysis failed", f"AI analysis failed: {str(e)}", "Low"


@api_router.post("/upload", response_model=FileUploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """Handle CSV/Excel file upload and parse accounts"""
    try:
        contents = await file.read()
        
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        elif file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="File must be CSV or Excel format")
        
        if len(df.columns) < 1:
            raise HTTPException(status_code=400, detail="File must have at least one column")
        
        # Get column names
        columns = df.columns.tolist()
        
        # Create preview (first 5 rows)
        preview = df.head(5).to_dict('records')
        
        # Convert all data to accounts format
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
    
    # Map fields
    mapped_data = {}
    if request.field_mapping:
        fm = request.field_mapping
        if fm.name:
            mapped_data['name'] = account_data.get(fm.name, '')
        if fm.url:
            mapped_data['url'] = account_data.get(fm.url, '')
    else:
        mapped_data = account_data
    
    # Helper function to extract company name from domain
    def extract_company_name_from_domain(url):
        if not url:
            return None
        # Remove http://, https://, www.
        import re
        domain = re.sub(r'^https?://', '', url)
        domain = re.sub(r'^www\.', '', domain)
        # Get base domain (before first /)
        domain = domain.split('/')[0]
        # Remove TLD (.com, .co.uk, etc)
        domain = re.sub(r'\.(com|net|org|io|co|ai|dev|app|tech|cloud|xyz|info|biz|uk|us|eu|de|fr|ca|au).*$', '', domain)
        # Capitalize first letter
        return domain.capitalize() if domain else None
    
    # Get name and URL - prioritize provided name, fallback to domain extraction
    name = str(mapped_data.get('name', '')).strip()
    url = str(mapped_data.get('url', '')).strip() if mapped_data.get('url') else None
    
    # If no name but URL provided, extract name from domain
    if not name and url:
        name = extract_company_name_from_domain(url)
        if name:
            logging.info(f"Extracted company name '{name}' from domain '{url}'")
    
    # Validation: must have at least name OR url
    if not name and not url:
        raise ValueError("Must provide either company name or URL for enrichment")
    
    # Use "Unknown" only as last resort
    if not name:
        name = "Unknown"
    
    method_key = '_'.join(sorted(request.methods))
    enrichment_fields_key = '_'.join(sorted(request.enrichment_fields or []))
    cache_key = (name.lower(), url.lower() if url else '', method_key, 'enrichment', enrichment_fields_key)
    
    # Check cache
    if cache_key in analysis_cache:
        logging.info(f"Cache hit for enrichment: {name}")
        return analysis_cache[cache_key]
    
    async with semaphore:
        # Perform web research if using research methods
        web_research_context = ""
        if "ai_claude_research" in request.methods or "ai_gemini_research" in request.methods:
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
        
        # Determine AI provider
        if "ai_claude" in request.methods or "ai_claude_research" in request.methods:
            provider = "anthropic"
            model = "claude-4-sonnet-20250514"
            method_name = "AI Enrichment (Claude Sonnet 4)"
        else:
            provider = "gemini"
            model = "gemini-2.5-pro"
            method_name = "AI Enrichment (Gemini 2.5 Pro)"
        
        # Enrich company data
        enriched_data = await enrich_company_data(
            mapped_data,
            provider,
            model,
            request.enrichment_fields or [],
            web_research_context
        )
        
        # Calculate SAM Score
        sam_score, breakdown, confidence = calculate_sam_score(enriched_data)
        
        # Create enrichment object
        enrichment = EnrichmentData(
            name=name,
            url=url,
            **enriched_data,
            method_used=method_name,
            sam_score=sam_score,
            sam_score_breakdown=breakdown,
            data_confidence=confidence
        )
        
        # Check if enrichment already exists in database (by name and URL)
        existing = await db.enrichments.find_one({
            "name": name,
            "url": url
        })
        
        # Store in database (update if exists, insert if new)
        doc = enrichment.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        
        if existing:
            # Update existing record
            await db.enrichments.update_one(
                {"name": name, "url": url},
                {"$set": doc}
            )
            logging.info(f"Updated existing enrichment for {name} - SAM Score: {sam_score}")
        else:
            # Insert new record
            await db.enrichments.insert_one(doc)
            logging.info(f"Inserted new enrichment for {name} - SAM Score: {sam_score}")
        
        # Cache the result
        analysis_cache[cache_key] = enrichment
        
        return enrichment


async def process_single_account(account_data: dict, request: AnalysisRequest, semaphore: asyncio.Semaphore) -> Account:
    """Process a single account with rate limiting and caching"""
    
    # Map fields FIRST before creating cache key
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
        # Fallback to old logic
        mapped_data = account_data
    
    # Create cache key using mapped data
    name = str(mapped_data.get('name', 'Unknown'))
    url = str(mapped_data.get('url', '')) if mapped_data.get('url') else None
    method_key = '_'.join(sorted(request.methods))
    cache_key = (name.lower(), url.lower() if url else '', method_key, request.analysis_depth)
    
    # Check cache first
    if cache_key in analysis_cache:
        logging.info(f"Cache hit for {name}")
        return analysis_cache[cache_key]
    
    # Ensure we have at least name
    if 'name' not in mapped_data:
        # Try to find it
        for key, value in account_data.items():
            key_lower = str(key).lower()
            if 'name' in key_lower or 'company' in key_lower or 'account' in key_lower:
                mapped_data['name'] = value
                break
    
    async with semaphore:
        
        # Try to find URL if not mapped
        if 'url' not in mapped_data:
            for key, value in account_data.items():
                key_lower = str(key).lower()
                if 'url' in key_lower or 'website' in key_lower or 'link' in key_lower:
                    mapped_data['url'] = value
                    break
        
        account = Account(
            name=str(mapped_data.get('name', 'Unknown')),
            url=str(mapped_data.get('url', '')) if mapped_data.get('url') else None,
            domain=str(mapped_data.get('domain', '')) if mapped_data.get('domain') else None,
            headquarters=str(mapped_data.get('headquarters', '')) if mapped_data.get('headquarters') else None,
            employees=str(mapped_data.get('employees', '')) if mapped_data.get('employees') else None
        )
        
        # Apply selected methods
        if "ai_claude_research" in request.methods or "ai_gemini_research" in request.methods:
            # Web research enhanced AI
            use_web = True
            if "ai_claude_research" in request.methods:
                provider = "anthropic"
                model = "claude-4-sonnet-20250514"
                method_name = "AI Analysis with Web Research (Claude Sonnet 4)"
            else:
                provider = "gemini"
                model = "gemini-2.5-pro"
                method_name = "AI Analysis with Web Research (Gemini 2.5 Pro)"
            
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data,
                provider,
                model,
                request.analysis_depth,
                use_web_research=use_web
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = method_name
            
        elif "ai_claude" in request.methods:
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data,
                "anthropic",
                "claude-4-sonnet-20250514",
                request.analysis_depth,
                use_smart_domain_check=True
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "AI Analysis (Claude Sonnet 4)"
            
        elif "ai_gemini" in request.methods:
            region, short_just, detailed_just, confidence = await analyze_with_ai(
                mapped_data,
                "gemini",
                "gemini-2.5-pro",
                request.analysis_depth,
                use_smart_domain_check=True
            )
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "AI Analysis (Gemini 2.5 Pro)"
            
        elif "domain" in request.methods:
            region, short_just, detailed_just, confidence = analyze_domain(account.url)
            account.region = region
            account.short_justification = short_just
            account.justification = detailed_just
            account.confidence = confidence
            account.method_used = "Domain Analysis"
        
        # Store in database
        doc = account.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.accounts.insert_one(doc)
        
        # Cache the result
        analysis_cache[cache_key] = account
        logging.info(f"Cached result for {name}")
        
        return account


async def process_batch_with_progress(job_id: str, request: AnalysisRequest):
    """Process accounts in batches with progress tracking"""
    total = len(request.accounts)
    processed = 0
    batch_size = 15  # Increased from 10 for better throughput
    
    analysis_progress[job_id] = {
        "status": "processing",
        "processed": 0,
        "total": total,
        "percentage": 0.0,
        "message": "Starting analysis..."
    }
    
    try:
        # Increased concurrent requests for faster processing
        max_concurrent = 12  # Increased from 5
        semaphore = asyncio.Semaphore(max_concurrent)
        
        # Process in batches
        for i in range(0, total, batch_size):
            batch = request.accounts[i:i + batch_size]
            
            # Update progress
            analysis_progress[job_id]["message"] = f"Processing batch {i//batch_size + 1} of {(total + batch_size - 1)//batch_size}..."
            
            # Process batch in parallel
            tasks = [
                process_single_account(account_data, request, semaphore)
                for account_data in batch
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Count successful results
            for result in results:
                if not isinstance(result, Exception):
                    processed += 1
            
            # Update progress
            percentage = (processed / total) * 100
            analysis_progress[job_id].update({
                "processed": processed,
                "percentage": round(percentage, 2),
                "message": f"Processed {processed} of {total} accounts..."
            })
        
        # Mark as completed
        analysis_progress[job_id].update({
            "status": "completed",
            "message": f"Successfully analyzed {processed} accounts!"
        })
        
    except Exception as e:
        logging.error(f"Batch processing error: {str(e)}")
        analysis_progress[job_id].update({
            "status": "failed",
            "message": f"Analysis failed: {str(e)}"
        })


@api_router.post("/analyze")
async def analyze_accounts(request: AnalysisRequest, background: bool = False):
    """Analyze or enrich accounts using selected methods with parallel processing
    
    Args:
        request: Analysis request with accounts and settings
        background: If True, process in background and return job_id for progress tracking
    """
    
    total_accounts = len(request.accounts)
    
    # Create job_id for progress tracking
    job_id = str(uuid.uuid4())
    
    # For large files (>50 accounts), recommend background processing
    if total_accounts > 50 and not background:
        logging.info(f"Large batch ({total_accounts} accounts) - processing in batches with progress")
    
    # Always use background processing now for progress tracking
    if background or total_accounts > 20:
        # Start background task
        asyncio.create_task(process_batch_with_progress(job_id, request))
        return {
            "results": [],
            "total_processed": 0,
            "job_id": job_id,
            "mode": request.mode
        }
    
    # Regular processing with progress tracking
    max_concurrent = 12
    semaphore = asyncio.Semaphore(max_concurrent)
    batch_size = 15
    
    all_results = []
    processed = 0
    
    # Determine processing function based on mode
    if request.mode == "enrichment":
        process_function = process_single_enrichment
        action_word = "enriched"
    else:
        process_function = process_single_account
        action_word = "analyzed"
    
    # Initialize progress tracking
    analysis_progress[job_id] = {
        "status": "processing",
        "processed": 0,
        "total": total_accounts,
        "percentage": 0.0,
        "message": f"Starting {action_word}..."
    }
    
    try:
        # Process in batches with progress updates
        for i in range(0, total_accounts, batch_size):
            batch = request.accounts[i:i + batch_size]
            
            analysis_progress[job_id]["message"] = f"Processing batch {i//batch_size + 1}..."
            
            tasks = [
                process_function(account_data, request, semaphore)
                for account_data in batch
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out exceptions and collect results
            for result in results:
                if isinstance(result, Exception):
                    logging.error(f"Error processing account: {str(result)}")
                else:
                    all_results.append(result)
                    processed += 1
            
            # Update progress
            percentage = (processed / total_accounts) * 100
            analysis_progress[job_id].update({
                "processed": processed,
                "percentage": round(percentage, 2),
                "message": f"Processed {processed} of {total_accounts} accounts..."
            })
        
        # Mark as completed
        analysis_progress[job_id].update({
            "status": "completed",
            "message": f"Successfully {action_word} {processed} accounts!"
        })
        
    except Exception as e:
        logging.error(f"Processing error: {str(e)}")
        analysis_progress[job_id].update({
            "status": "failed",
            "message": f"Processing failed: {str(e)}"
        })
    
    return {
        "results": all_results,
        "total_processed": len(all_results),
        "job_id": job_id,
        "mode": request.mode
    }


@api_router.get("/progress/{job_id}", response_model=ProgressResponse)
async def get_progress(job_id: str):
    """Get progress of a background analysis job"""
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
    """Get all analyzed or enriched accounts"""
    
    if mode == "enrichment":
        # Get enrichment results
        results = await db.enrichments.find({}, {"_id": 0}).to_list(None)
        
        # Calculate SAM scores for records that don't have them
        for item in results:
            if 'sam_score' not in item or item.get('sam_score') is None:
                sam_score, breakdown, confidence = calculate_sam_score(item)
                item['sam_score'] = sam_score
                item['sam_score_breakdown'] = breakdown
                item['data_confidence'] = confidence
                
                # Update in database
                await db.enrichments.update_one(
                    {"id": item["id"]},
                    {"$set": {
                        "sam_score": sam_score,
                        "sam_score_breakdown": breakdown,
                        "data_confidence": confidence
                    }}
                )
                logging.info(f"Calculated SAM score for {item.get('name')}: {sam_score}")
    else:
        # Get classification results
        results = await db.accounts.find({}, {"_id": 0}).to_list(None)
    
    for item in results:
        if isinstance(item.get('created_at'), str):
            item['created_at'] = datetime.fromisoformat(item['created_at'])
    
    return results


@api_router.post("/enrichments/deduplicate")
async def deduplicate_enrichments():
    """Remove duplicate enrichments, keeping only the most recent for each name+URL combination"""
    
    # Get all enrichments
    all_enrichments = await db.enrichments.find({}).to_list(None)
    
    # Group by name+url
    groups = {}
    for enrich in all_enrichments:
        key = (enrich.get('name'), enrich.get('url'))
        if key not in groups:
            groups[key] = []
        groups[key].append(enrich)
    
    deleted_count = 0
    kept_count = 0
    
    # For each group, keep only the most recent (by created_at)
    for key, enrichments in groups.items():
        if len(enrichments) > 1:
            # Sort by created_at descending
            sorted_enrichments = sorted(
                enrichments, 
                key=lambda x: x.get('created_at', ''), 
                reverse=True
            )
            
            # Keep the first (most recent), delete the rest
            to_delete = sorted_enrichments[1:]
            for enrich in to_delete:
                await db.enrichments.delete_one({"_id": enrich["_id"]})
                deleted_count += 1
            
            kept_count += 1
        else:
            kept_count += 1
    
    return {
        "message": "Deduplication complete",
        "deleted": deleted_count,
        "kept": kept_count,
        "total_before": len(all_enrichments),
        "total_after": kept_count
    }


@api_router.delete("/results")
async def clear_results(mode: str = "classification"):
    """Clear all results"""
    if mode == "enrichment":
        result = await db.enrichments.delete_many({})
    else:
        result = await db.accounts.delete_many({})
    return {"deleted_count": result.deleted_count, "mode": mode}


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


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()