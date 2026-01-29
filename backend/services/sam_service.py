"""SAM (Strategic Account Management) Score calculation service."""
import re
from typing import Dict, Tuple


class SAMScoreService:
    """Service for calculating SAM scores based on enriched company data."""

    # Funding stage scores
    FUNDING_STAGE_SCORES = {
        'Seed': 0.8, 'Pre-Seed': 0.7,
        'Series A': 1.0, 'Series B': 1.0, 'Series C': 1.0,
        'Series D': 0.7, 'Series E': 0.6, 'Series F': 0.5,
        'IPO': 0.4, 'Acquired': 0.3, 'Bootstrapped': 0.5
    }

    # Tech keywords for dev intensity scoring
    TECH_KEYWORDS = [
        'api', 'platform', 'cloud', 'developer', 'saas', 'infrastructure',
        'kubernetes', 'serverless', 'microservice', 'integration'
    ]

    @classmethod
    def calculate(cls, enrichment_data: dict) -> Tuple[float, Dict, float]:
        """
        Calculate SAM Score based on enriched company data.

        Args:
            enrichment_data: Dictionary containing enriched company information

        Returns:
            Tuple of (sam_score, breakdown, confidence)
        """
        fields_present = 0
        total_fields = 8

        # Calculate SCALE component (40% weight)
        scale, scale_components, scale_fields = cls._calculate_scale(enrichment_data)
        fields_present += scale_fields

        # Calculate DEV INTENSITY component (35% weight)
        dev_intensity, dev_components, dev_fields = cls._calculate_dev_intensity(enrichment_data)
        fields_present += dev_fields

        # Calculate GROWTH component (25% weight)
        growth, growth_components, growth_fields = cls._calculate_growth(
            enrichment_data,
            scale_components.get('funding', 0)
        )
        fields_present += growth_fields

        # Calculate final SAM score
        sam_score = 100 * (0.40 * scale + 0.35 * dev_intensity + 0.25 * growth)
        confidence = fields_present / total_fields

        breakdown = {
            'scale': round(scale * 100, 1),
            'scale_components': scale_components,
            'dev_intensity': round(dev_intensity * 100, 1),
            'dev_intensity_components': dev_components,
            'growth': round(growth * 100, 1),
            'growth_components': growth_components
        }

        return round(sam_score, 1), breakdown, round(confidence, 2)

    @classmethod
    def _calculate_scale(cls, data: dict) -> Tuple[float, Dict, int]:
        """Calculate the scale component of SAM score."""
        fields_present = 0

        # Revenue scoring
        revenue_range = data.get('revenue_range', '')
        revenue_score = 0
        if revenue_range and revenue_range != 'Unknown':
            fields_present += 1
            revenue_mid = cls._extract_midpoint(revenue_range)
            revenue_score = cls._normalize(revenue_mid / 1_000_000, 100)

        # Funding stage scoring
        funding_stage = data.get('funding_stage', '')
        funding_score = 0
        if funding_stage and funding_stage != 'Unknown':
            fields_present += 1
            for stage_key, score in cls.FUNDING_STAGE_SCORES.items():
                if stage_key.lower() in funding_stage.lower():
                    funding_score = score
                    break

        # Employee scoring
        employee_range = data.get('employee_range', '')
        employee_score = 0
        if employee_range and employee_range != 'Unknown':
            fields_present += 1
            employee_mid = cls._extract_midpoint(employee_range)
            employee_score = cls._normalize(employee_mid, 5000)

        scale = 0.50 * revenue_score + 0.30 * funding_score + 0.20 * employee_score

        components = {
            'revenue': round(revenue_score * 100, 1),
            'funding': round(funding_score * 100, 1),
            'employees': round(employee_score * 100, 1)
        }

        return scale, components, fields_present

    @classmethod
    def _calculate_dev_intensity(cls, data: dict) -> Tuple[float, Dict, int]:
        """Calculate the developer intensity component of SAM score."""
        fields_present = 0

        # Business type scoring
        business_type = data.get('business_type', '')
        business_type_score = 0
        if business_type and business_type != 'Unknown':
            fields_present += 1
            if 'Digital Native' in business_type:
                business_type_score = 1.0
            elif 'Digitally Transformed' in business_type:
                business_type_score = 0.6
            elif 'Traditional' in business_type:
                business_type_score = 0.3

        # Revenue model scoring
        revenue_model = data.get('revenue_model', '')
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

        # Tech keywords scoring
        description = data.get('description', '')
        tech_keywords_score = cls._calculate_tech_keywords_score(description)
        if description and description != 'Unknown':
            fields_present += 1

        dev_intensity = 0.50 * business_type_score + 0.30 * revenue_model_score + 0.20 * tech_keywords_score

        components = {
            'business_type': round(business_type_score * 100, 1),
            'revenue_model': round(revenue_model_score * 100, 1),
            'tech_keywords': round(tech_keywords_score * 100, 1)
        }

        return dev_intensity, components, fields_present

    @classmethod
    def _calculate_growth(cls, data: dict, funding_score: float) -> Tuple[float, Dict, int]:
        """Calculate the growth component of SAM score."""
        fields_present = 0

        # Stage scoring
        stage = data.get('stage', '')
        stage_score = 0
        if stage and stage != 'Unknown':
            fields_present += 1
            if 'Startup' in stage:
                stage_score = 1.0
            elif 'Growth' in stage:
                stage_score = 0.7
            elif 'Established' in stage:
                stage_score = 0.4

        growth = 0.60 * stage_score + 0.40 * (funding_score / 100)

        components = {
            'stage': round(stage_score * 100, 1),
            'funding_momentum': round(funding_score, 1)
        }

        return growth, components, fields_present

    @classmethod
    def _extract_midpoint(cls, range_str: str) -> float:
        """Extract the midpoint from a range string."""
        if not range_str or range_str == 'Unknown':
            return 0
        numbers = re.findall(r'[\d,]+', str(range_str).replace(',', ''))
        if len(numbers) >= 2:
            return (float(numbers[0]) + float(numbers[1])) / 2
        elif len(numbers) == 1:
            return float(numbers[0])
        return 0

    @classmethod
    def _normalize(cls, value: float, max_val: float, min_val: float = 0) -> float:
        """Normalize a value to 0-1 range."""
        if max_val == min_val:
            return 0
        return min(max(((value - min_val) / (max_val - min_val)), 0), 1)

    @classmethod
    def _calculate_tech_keywords_score(cls, description: str) -> float:
        """Calculate tech keywords score from description."""
        if not description or description == 'Unknown':
            return 0
        desc_lower = description.lower()
        matches = sum(1 for kw in cls.TECH_KEYWORDS if kw in desc_lower)
        return min(matches / 3, 1.0)
