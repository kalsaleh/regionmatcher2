"""AI-powered region analysis service."""
import logging
from typing import Tuple, Optional
from llm_helper import call_llm
from web_research_service import WebResearchService
from .domain_service import DomainService


class AIService:
    """Service for AI-powered region classification."""

    DEPTH_PROMPTS = {
        "light": "Based on the provided information, quickly determine if this company is based in EMEA, AMER, or APAC.",
        "medium": "Analyze the provided company information to determine if this company is based in EMEA, AMER, or APAC.",
        "deep": "Perform a comprehensive analysis of this company to determine if it is based in EMEA, AMER, or APAC."
    }

    MODEL_CONFIGS = {
        "ai_claude": ("anthropic", "claude-3-5-sonnet-20241022", "AI Analysis (Claude)"),
        "ai_claude_research": ("anthropic", "claude-3-5-sonnet-20241022", "AI Analysis with Web Research (Claude)"),
        "ai_gemini": ("gemini", "gemini-2.0-flash-exp", "AI Analysis (Gemini)"),
        "ai_gemini_research": ("gemini", "gemini-2.0-flash-exp", "AI Analysis with Web Research (Gemini)"),
        "ai_openai": ("openai", "gpt-4o", "AI Analysis (ChatGPT)"),
        "ai_openai_research": ("openai", "gpt-4o", "AI Analysis with Web Research (ChatGPT)"),
    }

    def __init__(self):
        self.web_research_service = WebResearchService()

    async def analyze(
        self,
        account_data: dict,
        model_provider: str,
        model_name: str,
        depth: str,
        use_smart_domain_check: bool = False,
        use_web_research: bool = False
    ) -> Tuple[str, str, str, str]:
        """
        Perform AI-powered region analysis on account data.

        Args:
            account_data: Dictionary containing company information
            model_provider: The LLM provider (anthropic, gemini, openai)
            model_name: The specific model to use
            depth: Analysis depth (light, medium, deep)
            use_smart_domain_check: Whether to check domain first for quick results
            use_web_research: Whether to scrape company website for context

        Returns:
            Tuple of (region, short_justification, detailed_justification, confidence)
        """
        # Smart domain check for light analysis
        if use_smart_domain_check and depth == "light" and account_data.get('url'):
            region, short, detailed, confidence = DomainService.analyze(account_data.get('url'))
            if confidence == "High":
                logging.info(f"Smart mode: Using domain-only for {account_data.get('name')}")
                return region, short, detailed, confidence

        # Web research if enabled
        web_research_context = ""
        if use_web_research:
            web_research_context = await self._get_web_research_context(account_data)

        # Build context for LLM
        context = self._build_context(account_data, web_research_context)

        # Create prompt
        prompt = self._create_prompt(depth, context)

        try:
            response = await call_llm(
                model_provider,
                model_name,
                prompt,
                system_message="You are an expert business analyst specializing in company geographical classification."
            )
            return self._parse_response(response)

        except Exception as e:
            logging.error(f"AI analysis error: {str(e)}")
            return "Unknown", "Analysis failed", f"AI analysis failed: {str(e)}", "Low"

    async def _get_web_research_context(self, account_data: dict) -> str:
        """Perform web research and return formatted context."""
        try:
            research_data = await self.web_research_service.research_company(
                url=account_data.get('url'),
                company_name=account_data.get('name')
            )
            return self.web_research_service.format_research_for_ai(
                research_data,
                account_data.get('name'),
                account_data.get('url')
            )
        except Exception as e:
            logging.error(f"Web research failed: {str(e)}")
            return ""

    def _build_context(self, account_data: dict, web_research_context: str) -> str:
        """Build context string from account data."""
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

        return context

    def _create_prompt(self, depth: str, context: str) -> str:
        """Create the analysis prompt."""
        return f"""{self.DEPTH_PROMPTS[depth]}

{context}

Provide your response in the following format:
REGION: [EMEA/AMER/APAC]
CONFIDENCE: [High/Medium/Low]
SHORT_JUSTIFICATION: [1-2 sentence summary]
DETAILED_JUSTIFICATION: [Comprehensive explanation]
"""

    def _parse_response(self, response: str) -> Tuple[str, str, str, str]:
        """Parse the LLM response into structured output."""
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
                detailed_justification = '\n'.join(lines[i + 1:]).strip()
                if not detailed_justification:
                    detailed_justification = line.split('DETAILED_JUSTIFICATION:')[1].strip()

        return region, short_justification, detailed_justification, confidence

    @classmethod
    def get_model_config(cls, method: str) -> Optional[Tuple[str, str, str]]:
        """Get model configuration for a given method."""
        return cls.MODEL_CONFIGS.get(method)

    @classmethod
    def is_research_method(cls, method: str) -> bool:
        """Check if a method includes web research."""
        return method.endswith('_research')
