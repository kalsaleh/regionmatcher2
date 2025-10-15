"""
Web Research Service for Enhanced Company Analysis
Scrapes company websites to gather additional context for AI analysis
"""
import aiohttp
import asyncio
from bs4 import BeautifulSoup
from typing import Optional, Dict
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class WebResearchService:
    """Service for gathering web-based company information"""
    
    def __init__(self):
        self.timeout = aiohttp.ClientTimeout(total=10)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    async def research_company(self, url: Optional[str], company_name: Optional[str]) -> Dict[str, any]:
        """
        Research a company by scraping their website
        
        Args:
            url: Company website URL
            company_name: Company name for fallback
            
        Returns:
            Dictionary with researched information
        """
        result = {
            "website_content": None,
            "about_text": None,
            "contact_info": None,
            "found_locations": [],
            "meta_description": None,
            "title": None
        }
        
        if not url:
            logger.info(f"No URL provided for {company_name}")
            return result
        
        # Ensure URL has protocol
        if not url.startswith(('http://', 'https://')):
            url = f'https://{url}'
        
        try:
            async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
                # Scrape main page
                main_content = await self._scrape_page(session, url)
                if main_content:
                    result.update(main_content)
                
                # Try to scrape about page
                about_url = self._get_about_url(url)
                if about_url:
                    about_content = await self._scrape_page(session, about_url)
                    if about_content and about_content.get('website_content'):
                        result['about_text'] = about_content['website_content'][:1000]
                
                logger.info(f"Successfully researched {url}")
                
        except Exception as e:
            logger.error(f"Error researching {url}: {str(e)}")
        
        return result
    
    async def _scrape_page(self, session: aiohttp.ClientSession, url: str) -> Optional[Dict]:
        """Scrape a single page"""
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    return self._parse_html(html)
                else:
                    logger.warning(f"Non-200 status {response.status} for {url}")
                    return None
        except asyncio.TimeoutError:
            logger.warning(f"Timeout scraping {url}")
            return None
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return None
    
    def _parse_html(self, html: str) -> Dict:
        """Parse HTML and extract relevant information"""
        soup = BeautifulSoup(html, 'html.parser')
        
        result = {}
        
        # Extract title
        title = soup.find('title')
        if title:
            result['title'] = title.get_text().strip()
        
        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            result['meta_description'] = meta_desc['content']
        
        # Extract main text content (limit to first 2000 chars)
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer"]):
            script.decompose()
        
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        result['website_content'] = text[:2000]
        
        # Look for location-related keywords
        locations = self._extract_locations(text)
        if locations:
            result['found_locations'] = locations
        
        # Look for contact info
        contact = self._extract_contact_info(soup)
        if contact:
            result['contact_info'] = contact
        
        return result
    
    def _extract_locations(self, text: str) -> list:
        """Extract location mentions from text"""
        # Common location indicators
        location_keywords = [
            'headquarters', 'headquartered', 'based in', 'located in',
            'offices in', 'founded in', 'hq'
        ]
        
        locations = []
        text_lower = text.lower()
        
        for keyword in location_keywords:
            if keyword in text_lower:
                # Get surrounding context (100 chars)
                idx = text_lower.find(keyword)
                context = text[max(0, idx-20):min(len(text), idx+150)]
                locations.append(context.strip())
        
        return locations[:3]  # Return up to 3 location mentions
    
    def _extract_contact_info(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract contact information"""
        # Look for contact page link or address
        contact_elements = soup.find_all(['address', 'div'], class_=['contact', 'address', 'location'])
        
        if contact_elements:
            return contact_elements[0].get_text().strip()[:200]
        
        return None
    
    def _get_about_url(self, base_url: str) -> Optional[str]:
        """Generate likely about page URL"""
        parsed = urlparse(base_url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        
        # Try common about page patterns
        about_paths = ['/about', '/about-us', '/company', '/who-we-are']
        return f"{base}{about_paths[0]}"  # Return first option
    
    def format_research_for_ai(self, research_data: Dict, company_name: Optional[str], url: Optional[str]) -> str:
        """
        Format researched data into a prompt addition for AI
        
        Args:
            research_data: Dictionary from research_company()
            company_name: Company name
            url: Company URL
            
        Returns:
            Formatted string to add to AI prompt
        """
        prompt_addition = f"\n\n=== WEB RESEARCH DATA ===\n"
        prompt_addition += f"Researched: {url or company_name}\n\n"
        
        if research_data.get('title'):
            prompt_addition += f"Website Title: {research_data['title']}\n\n"
        
        if research_data.get('meta_description'):
            prompt_addition += f"Description: {research_data['meta_description']}\n\n"
        
        if research_data.get('website_content'):
            prompt_addition += f"Website Content:\n{research_data['website_content']}\n\n"
        
        if research_data.get('found_locations'):
            prompt_addition += "Location Mentions:\n"
            for loc in research_data['found_locations']:
                prompt_addition += f"- {loc}\n"
            prompt_addition += "\n"
        
        if research_data.get('contact_info'):
            prompt_addition += f"Contact Info: {research_data['contact_info']}\n\n"
        
        prompt_addition += "=== END WEB RESEARCH ===\n\n"
        prompt_addition += "Use the above web research data to provide more accurate analysis. "
        prompt_addition += "Prioritize information found in the web research over general knowledge.\n"
        
        return prompt_addition
