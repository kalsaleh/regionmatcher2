"""Domain-based region detection service."""
from typing import Optional, Tuple


class DomainService:
    """Service for domain-based region classification."""

    # Regional TLD mappings
    EMEA_TLDS = [
        '.eu', '.uk', '.de', '.fr', '.it', '.es', '.nl', '.be', '.ch', '.at',
        '.se', '.no', '.dk', '.fi', '.pl', '.cz', '.ie', '.pt', '.gr', '.hu',
        '.ro', '.ae', '.sa', '.za'
    ]

    APAC_TLDS = [
        '.jp', '.cn', '.au', '.sg', '.in', '.kr', '.nz', '.my', '.th', '.id',
        '.ph', '.vn', '.hk', '.tw', '.bd', '.pk', '.lk'
    ]

    AMER_TLDS = ['.us', '.ca', '.mx', '.br', '.ar', '.cl']

    @classmethod
    def analyze(cls, url: Optional[str]) -> Tuple[str, str, str, str]:
        """
        Analyze a URL to determine the company's region based on domain extension.

        Args:
            url: The company's URL or domain

        Returns:
            Tuple of (region, short_justification, detailed_justification, confidence)
        """
        if not url:
            return (
                "Unknown",
                "No URL provided",
                "Domain analysis: No URL available for analysis",
                "Low"
            )

        url_lower = url.lower()

        # Check EMEA domains
        for tld in cls.EMEA_TLDS:
            if tld in url_lower:
                return (
                    "EMEA",
                    f"Domain {tld} indicates EMEA region",
                    f"Domain analysis: URL contains '{tld}' which is commonly associated with EMEA region",
                    "High"
                )

        # Check APAC domains
        for tld in cls.APAC_TLDS:
            if tld in url_lower:
                return (
                    "APAC",
                    f"Domain {tld} indicates APAC region",
                    f"Domain analysis: URL contains '{tld}' which is commonly associated with APAC region",
                    "High"
                )

        # Check AMER domains
        for tld in cls.AMER_TLDS:
            if tld in url_lower:
                return (
                    "AMER",
                    f"Domain {tld} indicates AMER region",
                    f"Domain analysis: URL contains '{tld}' which is commonly associated with AMER region",
                    "High"
                )

        # Generic .com domain
        if '.com' in url_lower:
            return (
                "AMER",
                "Generic .com domain, likely AMER",
                "Domain analysis: .com domain, typically indicates AMER region but requires deeper analysis for confirmation",
                "Medium"
            )

        return (
            "Unknown",
            "Unable to determine from domain",
            "Domain analysis: Unable to determine region from domain extension.",
            "Low"
        )
