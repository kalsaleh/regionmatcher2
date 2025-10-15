# Employee Count Analysis - Deep Analysis Feature

## Overview
When using **Deep Analysis** mode, the AI now considers regional employee count patterns as an additional validation factor for company classification.

---

## How It Works

### Analysis Depth Levels

| Depth | Employee Count Analysis |
|-------|------------------------|
| **Light** | Not considered |
| **Medium** | Not considered |
| **Deep** | ✅ **Active** - Validates against regional patterns |

### Regional Employee Count Patterns

The AI is provided with these typical employment patterns by region:

#### AMER (Americas)
- **US Tech Giants**: 50,000 - 500,000+ employees
  - Examples: Apple, Google, Amazon, Microsoft
- **US Fortune 500**: Average 80,000+ employees
- **Validation**: Employee count helps confirm US-based tech companies

#### EMEA (Europe, Middle East, Africa)
- **European Multinationals**: 100,000 - 400,000 employees
  - Examples: Siemens, SAP, Deutsche Bank, Airbus
- **UK/German Large Corps**: 50,000 - 150,000 employees
- **Validation**: Matches established European enterprise patterns

#### APAC (Asia-Pacific)
- **Japanese Conglomerates**: 200,000 - 400,000 employees
  - Examples: Toyota, Sony, Hitachi
- **Chinese Tech Companies**: 50,000 - 300,000 employees
  - Examples: Alibaba, Tencent, Huawei
- **Indian IT Services**: 200,000 - 600,000 employees
  - Examples: TCS, Infosys, Wipro
- **Validation**: Distinctive patterns for Asian tech and services firms

#### Size Categories
- **Startups** (<500): Region harder to determine, relies on other factors
- **Mid-size** (500-10,000): Common across all regions
- **Enterprise** (10,000-50,000): Could be any region
- **Mega-corps** (50,000+): Check against regional patterns

---

## Important Notes

### Not a Primary Indicator
⚠️ **Employee count alone does NOT determine region**

The AI uses employee count as a **validating factor** that:
- ✅ Confirms other strong indicators (HQ, domain, name)
- ✅ Increases confidence when patterns match
- ✅ Highlights potential inconsistencies
- ❌ Does NOT override clear headquarters information

### Priority Hierarchy
1. **Headquarters Location** (Primary - most reliable)
2. **Company Name** (Strong - geographical indicators)
3. **Domain/URL** (Supporting - regional patterns)
4. **Employee Count** (Validating - pattern matching)
5. **Industry Context** (Supporting - regional specialization)

---

## Example Analyses

### Example 1: Indian IT Services Firm
**Input:**
```
Name: Wipro Limited
Headquarters: Bangalore, India
Employees: 250,000
```

**AI Analysis:**
```
Region: APAC (High Confidence)

Short: Wipro Limited is headquartered in Bangalore, India, 
and with 250,000 employees falls perfectly within the typical 
range for Indian IT services firms (200k-600k employees).

Detailed: The headquarters location in Bangalore definitively 
places this company in APAC. The employee count of 250,000 
aligns perfectly with the established pattern for Indian IT 
services firms (TCS, Infosys, Wipro: 200k-600k employees), 
providing additional validation for APAC classification.
```

### Example 2: European Multinational
**Input:**
```
Name: SAP SE
Headquarters: Walldorf, Germany
Employees: 105,000
URL: https://www.sap.com
```

**AI Analysis:**
```
Region: EMEA (High Confidence)

Short: SAP SE is headquartered in Walldorf, Germany, with 
the "SE" designation indicating European company structure, 
and its 105,000 employees align perfectly with typical 
European multinational patterns.

Detailed: Multiple indicators confirm EMEA classification. 
The headquarters in Walldorf, Germany is definitive. The 
"SE" (Societas Europaea) designation is a European corporate 
structure. The employee count of 105,000 falls within the 
typical range for European multinationals (100k-400k), 
validating the classification.
```

### Example 3: US Tech Company
**Input:**
```
Name: Salesforce
Headquarters: San Francisco, California, USA
Employees: 79,000
URL: https://www.salesforce.com
```

**AI Analysis:**
```
Region: AMER (High Confidence)

Short: Salesforce is headquartered in San Francisco, 
California, USA, and has 79,000 employees which aligns 
with typical US tech company patterns.

Detailed: Clear AMER classification based on San Francisco 
headquarters. The employee count of 79,000 is consistent 
with US Fortune 500 technology companies, providing additional 
confidence in the classification.
```

---

## Benefits

### 1. Enhanced Validation
- Catches inconsistencies between claimed HQ and employee patterns
- Increases confidence when patterns align
- Provides additional reasoning in justifications

### 2. Better for Edge Cases
- Companies with generic .com domains
- Multinationals with complex structures
- Companies with ambiguous names

### 3. Richer Justifications
- More detailed explanations
- Specific pattern matching
- Educational insights about regional business patterns

### 4. Industry-Specific Insights
- Recognizes Indian IT services patterns
- Identifies Japanese conglomerates
- Validates US tech company claims

---

## When Employee Count is Most Useful

### High Value Scenarios
✅ **Indian IT Services**: Very distinctive 200k-600k pattern
✅ **Japanese Conglomerates**: Distinctive 200k-400k pattern  
✅ **European Multinationals**: 100k-400k validation
✅ **US Tech Giants**: 50k-500k+ confirmation
✅ **Ambiguous .com domains**: Provides validation

### Limited Value Scenarios
⚠️ **Small companies** (<500): Region depends on other factors
⚠️ **Mid-size firms** (500-10k): Common across all regions
⚠️ **Startups**: Not enough scale to show patterns
⚠️ **Missing HQ data**: Cannot validate against location

---

## How to Use

### Step 1: Provide Employee Count
Include employee count in your data:
```csv
Company Name,Headquarters,Employees
Wipro,Bangalore India,250000
SAP,Walldorf Germany,105000
Google,Mountain View USA,150000
```

### Step 2: Select Deep Analysis
- Choose "Deep - Comprehensive Analysis" in the Analysis Depth dropdown
- This activates employee count pattern analysis
- Other depths (Light/Medium) do not include this feature

### Step 3: Review Justifications
- Short summaries will mention employee count when relevant
- Detailed justifications explain how employee count validates the classification
- Look for phrases like "aligns with regional patterns" or "typical for [region] companies"

---

## Technical Details

### Implementation
```python
if depth == "deep" and account_data.get('employees'):
    employee_context = """
Regional Employee Count Patterns:
- AMER: US tech giants 50k-500k+, Fortune 500 avg 80k+
- EMEA: European multinationals 100k-400k, UK/German 50k-150k
- APAC: Japanese conglomerates 200k-400k, Chinese tech 50k-300k,
        Indian IT services 200k-600k
...
"""
```

### When It Triggers
- Only in "deep" analysis mode
- Only when employee count is provided
- Adds ~500 tokens to the AI prompt
- Increases analysis time by ~2-3 seconds

---

## Best Practices

### 1. Always Provide Headquarters
Employee count is most valuable **with** headquarters data:
```
✅ Good: Name + HQ + Employees
⚠️ OK: Name + Employees (less reliable)
❌ Poor: Just Employees
```

### 2. Use for Large Companies
Most valuable for companies with 10,000+ employees where patterns are clear

### 3. Verify Unusual Patterns
If employee count doesn't match regional pattern, read detailed justification:
- AI may identify multinational with operations in multiple regions
- Could indicate holding company vs operational company
- May suggest data error

### 4. Update Employee Counts
Use recent data for best results:
- Employee counts change over time
- Mergers/acquisitions affect patterns
- Consider year-over-year growth

---

## FAQ

**Q: Does employee count alone determine the region?**
A: No. It's a validating factor used with headquarters, domain, and name.

**Q: What if my employee count doesn't match the pattern?**
A: The AI will still classify based on headquarters and other factors. It may note the discrepancy in the justification.

**Q: Is this available in Light or Medium analysis?**
A: No, only Deep analysis includes employee count pattern analysis.

**Q: What if I don't have employee count data?**
A: That's fine! Deep analysis works without it, using other factors.

**Q: How accurate are these employee count patterns?**
A: Based on publicly available data from Fortune 500, major tech companies, and industry reports. Patterns are general guidelines, not strict rules.

**Q: Can I see which pattern was matched?**
A: Yes! The detailed justification explains how the employee count validates the classification.

---

## Summary

Employee count analysis in Deep mode provides:
- ✅ Additional validation layer
- ✅ Increased confidence for clear patterns
- ✅ Richer, more educational justifications
- ✅ Better handling of ambiguous cases
- ✅ Industry-specific pattern recognition

Use it when you have employee data and want the most comprehensive analysis possible!
