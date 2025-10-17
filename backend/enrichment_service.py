"""
Company Enrichment Service
Extracts comprehensive company data using AI analysis
"""
import logging
from typing import Dict, List, Optional
from emergentintegrations.llm.chat import LlmChat, UserMessage
import os
import json
import uuid

logger = logging.getLogger(__name__)


async def enrich_company_data(
    account_data: dict,
    model_provider: str,
    model_name: str,
    requested_fields: List[str],
    web_research_context: str = ""
) -> Dict[str, any]:
    """
    Enrich company data using AI analysis
    
    Args:
        account_data: Company information
        model_provider: AI provider (anthropic, gemini)
        model_name: Specific model
        requested_fields: List of fields to enrich
        web_research_context: Optional web research data
        
    Returns:
        Dictionary with enriched data
    """
    
    # Build field descriptions for AI
    field_descriptions = {
        "founding_date": "Founding date or year (e.g., '2010', 'January 2010', '2010-01-15')",
        "founding_country": "Country where company was founded (e.g., 'United States', 'Germany')",
        "headquarters": "Full headquarters location (e.g., 'San Francisco, California, USA')",
        "hq_country": "Headquarters country only (e.g., 'United States', 'Germany', 'Japan')",
        "description": "Brief 1-2 sentence description of what the company does",
        "employee_count": "Exact number of employees if known (e.g., '5000', '250')",
        "employee_range": "Employee range: '1-10', '11-50', '51-200', '201-500', '501-1000', '1001-5000', '5001-10000', '10000+'",
        "funding_data": "Total funding raised if known (e.g., '$50M', '€100M', 'Bootstrapped')",
        "funding_stage": "Funding stage: 'Bootstrapped', 'Pre-seed', 'Seed', 'Series A', 'Series B', 'Series C', 'Series D', 'Series E', 'Series G', 'Public', 'Acquired', 'Unknown', 'N/A'",
        "revenue": "Annual revenue if known (e.g., '$500M', '€2B', 'Not Public')",
        "revenue_range": "Revenue range: '$0-$1M', '$1M-$10M', '$10M-$50M', '$50M-$100M', '$100M-$500M', '$500M-$1B', '$1B+'",
        "business_type": "One of: 'Digital Native' (born in cloud, selling primarily digitally), 'Digitally Transformed' (traditional business evolved digital), 'Traditional' (primarily offline/physical)",
        "revenue_model": "Primary revenue model: 'Subscription', 'B2B', 'B2C', 'Commission', 'Fees', 'Advertising', 'Marketplace', 'Licensing', 'Freemium', 'Transaction-based', 'Other'",
        "stage": "Company stage: 'Established' (mature, proven), 'Growth' (scaling rapidly), 'Startup' (early stage)"
    }
    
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
        context_parts.append(f"Employees: {account_data['employees']}")
    
    context = "\n".join(context_parts)
    if web_research_context:
        context += web_research_context
    
    # Build requested fields list
    fields_to_extract = "\n".join([f"- {field}: {field_descriptions.get(field, field)}" for field in requested_fields])
    
    prompt = f"""You are a company data enrichment specialist. Extract the following information about this company.

Company Information:
{context}

Please provide the following data points:
{fields_to_extract}

IMPORTANT: 
- Only provide information you are confident about
- Use "Unknown" if information is not available
- Be factual and concise
- For ranges, use standard formats provided

Provide your response in this exact format:
FIELD_NAME: value
(one per line)

Example:
hq_country: United States
employee_range: 1001-5000
business_type: Digital Native
revenue_model: Subscription
"""

    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"enrichment_{uuid.uuid4()}",
            system_message="You are an expert at extracting and analyzing company data."
        ).with_model(model_provider, model_name)
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Parse response
        enriched_data = parse_enrichment_response(response, requested_fields)
        
        logger.info(f"Successfully enriched data for {account_data.get('name')}")
        return enriched_data
        
    except Exception as e:
        logger.error(f"Enrichment error: {str(e)}")
        # Return empty dict with Unknown values
        return {field: "Unknown" for field in requested_fields}


def parse_enrichment_response(response: str, requested_fields: List[str]) -> Dict[str, str]:
    """
    Parse AI response into structured enrichment data
    
    Args:
        response: AI response text
        requested_fields: Fields that were requested
        
    Returns:
        Dictionary with field: value pairs
    """
    result = {}
    
    lines = response.split('\n')
    for line in lines:
        if ':' in line:
            parts = line.split(':', 1)
            if len(parts) == 2:
                field_name = parts[0].strip().lower().replace(' ', '_')
                value = parts[1].strip()
                
                # Map to expected field names
                if field_name in requested_fields:
                    result[field_name] = value
    
    # Fill in any missing fields with Unknown
    for field in requested_fields:
        if field not in result:
            result[field] = "Unknown"
    
    return result
