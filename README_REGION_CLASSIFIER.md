# Region Classifier - AI-Powered Account Analysis

## Overview
A sophisticated web application that analyzes company accounts and determines their regional classification (EMEA, AMER, or APAC) using multiple detection methods including AI-powered analysis.

## Features

### 🌍 Multiple Detection Methods
- **Domain-Based Logic**: Fast analysis using domain extensions (.uk, .jp, .com, etc.)
- **AI Analysis - Claude Sonnet 4**: Advanced AI-powered analysis with detailed reasoning (Recommended)
- **AI Analysis - Gemini 2.5 Pro**: Google's latest AI model for comprehensive analysis

You can select one or multiple methods for cross-validation!

### 📊 Configurable Analysis Depth
- **Light**: Quick analysis focusing on basic indicators
- **Medium**: Balanced approach with moderate detail (Recommended)
- **Deep**: Comprehensive analysis considering multiple factors

### 📁 Flexible Input Options
- **CSV Upload**: Upload comma-separated value files
- **Excel Upload**: Support for .xlsx and .xls formats
- **Manual Entry**: Add accounts one by one through the UI

### 🎯 Detailed Results
Each analysis provides:
- **Region Classification**: EMEA, AMER, or APAC
- **Confidence Level**: High, Medium, or Low
- **Method Used**: Which detection method was applied
- **Detailed Justification**: Comprehensive explanation of the classification reasoning

### 💾 Export Capabilities
- Export results to CSV format
- Includes all analysis details and justifications
- Easy to share and integrate with other tools

## How to Use

### Step 1: Configure Analysis Settings
1. Select your preferred detection method(s):
   - Domain-Based Logic for quick results
   - AI Claude for advanced analysis (Recommended)
   - AI Gemini for alternative AI perspective
2. Choose analysis depth: Light, Medium, or Deep

### Step 2: Upload Accounts
**Option A: File Upload**
- Prepare a CSV or Excel file with two columns:
  - Column 1: Company name
  - Column 2: Company URL/website
- Click the upload area and select your file
- The app will automatically parse and display your accounts

**Option B: Manual Entry**
- Enter company name and URL in the provided fields
- Click "Add Account" to add to your list

### Step 3: Analyze
- Click the "Analyze Accounts" button
- Wait for the analysis to complete
- The app will process each account using your selected methods

### Step 4: View & Export Results
- Switch to the "Results" tab to view your analysis
- Each result shows:
  - Company name and URL
  - Region classification (color-coded badge)
  - Confidence level
  - Detection method used
  - Detailed justification
- Click "Export" to download results as CSV
- Click "Clear" to remove all results and start fresh

## Sample Data Format

### CSV Format
```csv
name,url
Google,https://www.google.com
BBC,https://www.bbc.co.uk
Sony,https://www.sony.jp
Deutsche Bank,https://www.db.com
```

### Excel Format
| Company Name | Website |
|-------------|---------|
| Microsoft | https://www.microsoft.com |
| Siemens | https://www.siemens.com |
| Toyota | https://www.toyota.co.jp |

## Region Definitions

- **EMEA** (Europe, Middle East, Africa): Companies headquartered in European countries, Middle Eastern countries, or African countries
- **AMER** (Americas): Companies headquartered in North, Central, or South America
- **APAC** (Asia-Pacific): Companies headquartered in Asian countries or Pacific regions

## Technical Details

### Backend
- FastAPI for high-performance API endpoints
- MongoDB for data storage
- Emergent LLM integration for AI analysis
- Support for multiple LLM providers (Claude, Gemini)

### Frontend
- React for responsive UI
- Shadcn/UI components for modern design
- Real-time analysis progress tracking
- Beautiful gradient-based design system

### AI Models
- **Claude Sonnet 4**: Anthropic's latest model (claude-4-sonnet-20250514)
- **Gemini 2.5 Pro**: Google's advanced AI model (gemini-2.5-pro)

Both models use the Emergent LLM universal key for seamless integration.

## Sample Results

### Example: Google
- **Region**: AMER
- **Confidence**: High
- **Method**: AI Analysis (Claude Sonnet 4)
- **Justification**: "Google is definitively headquartered in the United States, specifically in Mountain View, California (Silicon Valley)..."

### Example: Deutsche Bank
- **Region**: EMEA
- **Confidence**: High  
- **Method**: AI Analysis (Gemini 2.5 Pro)
- **Justification**: "The evidence strongly points to an EMEA classification. 'Deutsche' is the German word for 'German,' directly indicating the company's origin..."

### Example: Sony
- **Region**: APAC
- **Confidence**: High
- **Method**: AI Analysis (Claude Sonnet 4)
- **Justification**: "https://www.sony.jp provides clear confirmation with the '.jp' domain extension, which is the country code top-level domain..."

## Tips for Best Results

1. **Use AI Analysis for Unknown Companies**: Domain logic works well for obvious cases, but AI provides deeper insights
2. **Select Multiple Methods**: Cross-validate results by using multiple detection methods
3. **Choose Appropriate Depth**: 
   - Light: For quick batch processing
   - Medium: Best balance of speed and accuracy
   - Deep: When you need comprehensive analysis
4. **Verify URLs**: Ensure URLs are complete (include https://)
5. **Review Justifications**: The AI provides detailed reasoning - read it to understand the classification

## Browser Support
- Chrome (Recommended)
- Firefox
- Safari
- Edge

## Credits
Built with ❤️ using Emergent AI Platform
Powered by Claude Sonnet 4 and Gemini 2.5 Pro
