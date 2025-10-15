from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import pandas as pd
import io
from emergentintegrations.llm.chat import LlmChat, UserMessage
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class Account(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: str
    region: Optional[str] = None
    justification: Optional[str] = None
    method_used: Optional[str] = None
    confidence: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AnalysisRequest(BaseModel):
    accounts: List[dict]
    methods: List[str]  # ["domain", "ai_claude", "ai_gemini"]
    analysis_depth: str  # "light", "medium", "deep"

class AnalysisResponse(BaseModel):
    results: List[Account]
    total_processed: int


def analyze_domain(url: str) -> tuple:
    """Simple domain-based region detection"""
    url_lower = url.lower()
    
    # EMEA domains
    emea_tlds = ['.eu', '.uk', '.de', '.fr', '.it', '.es', '.nl', '.be', '.ch', '.at', '.se', '.no', '.dk', '.fi', '.pl', '.cz', '.ie', '.pt', '.gr', '.hu', '.ro']
    # APAC domains
    apac_tlds = ['.jp', '.cn', '.au', '.sg', '.in', '.kr', '.nz', '.my', '.th', '.id', '.ph', '.vn', '.hk', '.tw']
    # AMER domains
    amer_tlds = ['.us', '.ca', '.mx', '.br', '.ar', '.cl', '.co']
    
    for tld in emea_tlds:
        if tld in url_lower:
            return "EMEA", f"Domain analysis: URL contains '{tld}' which is commonly associated with EMEA region", "High"
    
    for tld in apac_tlds:
        if tld in url_lower:
            return "APAC", f"Domain analysis: URL contains '{tld}' which is commonly associated with APAC region", "High"
    
    for tld in amer_tlds:
        if tld in url_lower:
            return "AMER", f"Domain analysis: URL contains '{tld}' which is commonly associated with AMER region", "High"
    
    # Default to AMER for .com and unknown
    if '.com' in url_lower:
        return "AMER", "Domain analysis: .com domain, typically indicates AMER region (requires deeper analysis for confirmation)", "Medium"
    
    return "Unknown", "Domain analysis: Unable to determine region from domain extension", "Low"


async def analyze_with_ai(account_name: str, account_url: str, model_provider: str, model_name: str, depth: str) -> tuple:
    """AI-powered region analysis using LLM"""
    
    depth_prompts = {
        "light": "Based on the company name and URL, quickly determine if this company is based in EMEA, AMER, or APAC.",
        "medium": "Analyze the company name and URL. Consider common indicators like domain extension, company name patterns, and known headquarters locations to determine if this company is based in EMEA, AMER, or APAC.",
        "deep": "Perform a comprehensive analysis of this company. Consider: 1) Domain extension and URL patterns, 2) Company name and any geographical indicators, 3) Known information about headquarters, 4) Industry patterns and regional presence, 5) Any other relevant factors. Determine if this company is based in EMEA (Europe, Middle East, Africa), AMER (Americas), or APAC (Asia-Pacific)."
    }
    
    prompt = f"""{depth_prompts[depth]}

Company Name: {account_name}
Company URL: {account_url}

Provide your response in the following format:
REGION: [EMEA/AMER/APAC]
CONFIDENCE: [High/Medium/Low]
JUSTIFICATION: [Detailed explanation of your reasoning]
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
        justification = response
        
        lines = response.split('\n')
        for line in lines:
            if 'REGION:' in line:
                region = line.split('REGION:')[1].strip().upper()
                # Ensure it's one of our valid regions
                if region not in ['EMEA', 'AMER', 'APAC']:
                    region = 'AMER'  # Default
            elif 'CONFIDENCE:' in line:
                confidence = line.split('CONFIDENCE:')[1].strip()
            elif 'JUSTIFICATION:' in line:
                justification = line.split('JUSTIFICATION:')[1].strip()
        
        return region, justification, confidence
        
    except Exception as e:
        logging.error(f"AI analysis error: {str(e)}")
        return "Unknown", f"AI analysis failed: {str(e)}", "Low"


@api_router.post("/upload")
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
        
        # Expect columns: name, url (flexible naming)
        if len(df.columns) < 2:
            raise HTTPException(status_code=400, detail="File must have at least 2 columns (name and url)")
        
        # Normalize column names
        df.columns = df.columns.str.lower().str.strip()
        
        # Try to find name and url columns
        name_col = None
        url_col = None
        
        for col in df.columns:
            if 'name' in col or 'company' in col or 'account' in col:
                name_col = col
            if 'url' in col or 'website' in col or 'link' in col or 'domain' in col:
                url_col = col
        
        if not name_col or not url_col:
            # Just use first two columns
            name_col = df.columns[0]
            url_col = df.columns[1]
        
        accounts = []
        for _, row in df.iterrows():
            if pd.notna(row[name_col]) and pd.notna(row[url_col]):
                accounts.append({
                    "name": str(row[name_col]),
                    "url": str(row[url_col])
                })
        
        return {"accounts": accounts, "count": len(accounts)}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@api_router.post("/analyze", response_model=AnalysisResponse)
async def analyze_accounts(request: AnalysisRequest):
    """Analyze accounts using selected methods"""
    results = []
    
    for account_data in request.accounts:
        account = Account(
            name=account_data['name'],
            url=account_data['url']
        )
        
        # Apply selected methods in priority order
        if "ai_claude" in request.methods:
            region, justification, confidence = await analyze_with_ai(
                account.name,
                account.url,
                "anthropic",
                "claude-4-sonnet-20250514",
                request.analysis_depth
            )
            account.region = region
            account.justification = justification
            account.confidence = confidence
            account.method_used = "AI Analysis (Claude Sonnet 4)"
            
        elif "ai_gemini" in request.methods:
            region, justification, confidence = await analyze_with_ai(
                account.name,
                account.url,
                "gemini",
                "gemini-2.5-pro",
                request.analysis_depth
            )
            account.region = region
            account.justification = justification
            account.confidence = confidence
            account.method_used = "AI Analysis (Gemini 2.5 Pro)"
            
        elif "domain" in request.methods:
            region, justification, confidence = analyze_domain(account.url)
            account.region = region
            account.justification = justification
            account.confidence = confidence
            account.method_used = "Domain Analysis"
        
        # Store in database
        doc = account.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.accounts.insert_one(doc)
        
        results.append(account)
    
    return AnalysisResponse(
        results=results,
        total_processed=len(results)
    )


@api_router.get("/results", response_model=List[Account])
async def get_results():
    """Get all analyzed accounts"""
    accounts = await db.accounts.find({}, {"_id": 0}).to_list(1000)
    
    for account in accounts:
        if isinstance(account['created_at'], str):
            account['created_at'] = datetime.fromisoformat(account['created_at'])
    
    return accounts


@api_router.delete("/results")
async def clear_results():
    """Clear all results"""
    result = await db.accounts.delete_many({})
    return {"deleted_count": result.deleted_count}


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