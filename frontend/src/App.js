import React, { useState, useEffect } from 'react';
import '@/App.css';
import axios from 'axios';
import { Upload, Download, Trash2, Settings, Globe, Brain, Sparkles, FileSpreadsheet } from 'lucide-react';
import * as XLSX from 'xlsx';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [accounts, setAccounts] = useState([]);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [file, setFile] = useState(null);
  
  // Settings
  const [selectedMethods, setSelectedMethods] = useState(['ai_claude']);
  const [analysisDepth, setAnalysisDepth] = useState('medium');
  
  // Field mapping
  const [columns, setColumns] = useState([]);
  const [fieldMapping, setFieldMapping] = useState({
    name: null,
    url: null,
    domain: null,
    headquarters: null,
    employees: null
  });
  const [showFieldMapping, setShowFieldMapping] = useState(false);
  
  // Expanded justifications
  const [expandedRows, setExpandedRows] = useState(new Set());
  
  // Progress tracking
  const [analysisProgress, setAnalysisProgress] = useState(null);
  const [jobId, setJobId] = useState(null);
  
  // Manual entry
  const [manualName, setManualName] = useState('');
  const [manualUrl, setManualUrl] = useState('');
  
  // Cache stats
  const [cacheStats, setCacheStats] = useState(null);
  
  // Mode selection
  const [mode, setMode] = useState('classification'); // 'classification' or 'enrichment'
  
  // Enrichment field selection
  const [enrichmentFields, setEnrichmentFields] = useState([
    'founding_date', 'founding_country', 'headquarters', 'hq_country',
    'description', 'employee_count', 'employee_range', 'funding_data',
    'funding_stage', 'revenue', 'revenue_range', 'business_type',
    'revenue_model', 'stage'
  ]);
  
  // Visible enrichment columns
  const [visibleEnrichmentColumns, setVisibleEnrichmentColumns] = useState({
    founding: true,
    headquarters: true,
    employees: true,
    revenue: true,
    business_type: true,
    revenue_model: true,
    funding: false,
    description: true // Always show description
  });

  useEffect(() => {
    loadResults();
    loadCacheStats();
  }, [mode]); // Reload when mode changes
  
  const loadCacheStats = async () => {
    try {
      const response = await axios.get(`${API}/cache/stats`);
      setCacheStats(response.data);
    } catch (error) {
      console.error('Error loading cache stats:', error);
    }
  };

  const loadResults = async () => {
    try {
      const response = await axios.get(`${API}/results?mode=${mode}`);
      setResults(response.data);
    } catch (error) {
      console.error('Error loading results:', error);
    }
  };

  const handleFileUpload = async (e) => {
    const uploadedFile = e.target.files[0];
    if (!uploadedFile) return;
    
    setFile(uploadedFile);
    setLoading(true);
    
    const formData = new FormData();
    formData.append('file', uploadedFile);
    
    try {
      const response = await axios.post(`${API}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      setAccounts(response.data.accounts);
      setColumns(response.data.columns);
      
      // Auto-detect field mapping
      const detectedMapping = { name: null, url: null, domain: null, headquarters: null, employees: null };
      response.data.columns.forEach(col => {
        const colLower = col.toLowerCase();
        if ((colLower.includes('name') || colLower.includes('company') || colLower.includes('account')) && !detectedMapping.name) {
          detectedMapping.name = col;
        }
        if ((colLower.includes('url') || colLower.includes('website') || colLower.includes('link')) && !detectedMapping.url) {
          detectedMapping.url = col;
        }
        if (colLower.includes('domain') && !detectedMapping.domain) {
          detectedMapping.domain = col;
        }
        if ((colLower.includes('headquarter') || colLower.includes('hq') || colLower.includes('location')) && !detectedMapping.headquarters) {
          detectedMapping.headquarters = col;
        }
        if ((colLower.includes('employee') || colLower.includes('staff') || colLower.includes('headcount')) && !detectedMapping.employees) {
          detectedMapping.employees = col;
        }
      });
      
      setFieldMapping(detectedMapping);
      setShowFieldMapping(true);
      toast.success(`Loaded ${response.data.count} accounts successfully! Please verify field mapping.`);
    } catch (error) {
      toast.error('Error uploading file: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleManualAdd = () => {
    // Require at least name OR url
    if (!manualName && !manualUrl) {
      toast.error('Please enter either company name or domain/URL');
      return;
    }
    
    setAccounts([...accounts, { name: manualName || null, url: manualUrl || null }]);
    setManualName('');
    setManualUrl('');
    toast.success('Account added!');
  };

  const pollProgress = async (jobId) => {
    const checkProgress = async () => {
      try {
        const response = await axios.get(`${API}/progress/${jobId}`);
        const progress = response.data;
        
        setAnalysisProgress(progress);
        
        if (progress.status === 'completed') {
          // Reload results
          await loadResults();
          await loadCacheStats();
          setAnalyzing(false);
          setAnalysisProgress(null);
          setJobId(null);
          
          // Show success notification with sound
          toast.success(`🎉 ${progress.message}`, {
            duration: 6000,
            style: {
              background: '#10b981',
              color: '#fff',
              fontSize: '16px',
              fontWeight: 'bold'
            }
          });
          
          return true; // Stop polling
        } else if (progress.status === 'failed') {
          setAnalyzing(false);
          setAnalysisProgress(null);
          setJobId(null);
          toast.error(`❌ ${progress.message}`, {
            duration: 5000
          });
          return true; // Stop polling
        }
        
        return false; // Continue polling
      } catch (error) {
        console.error('Error checking progress:', error);
        return false;
      }
    };
    
    // Poll every 1 second for more responsive updates
    const interval = setInterval(async () => {
      const done = await checkProgress();
      if (done) {
        clearInterval(interval);
      }
    }, 1000);
    
    // Initial check
    await checkProgress();
  };
  
  const handleAnalyze = async () => {
    if (accounts.length === 0) {
      toast.error('Please upload accounts first');
      return;
    }
    
    if (selectedMethods.length === 0) {
      toast.error('Please select at least one analysis method');
      return;
    }
    
    if (showFieldMapping && !fieldMapping.name) {
      toast.error('Please map at least the Name field');
      return;
    }
    
    setAnalyzing(true);
    setAnalysisProgress(null);
    
    const useBackground = accounts.length > 20; // Lowered threshold for progress tracking
    
    try {
      toast.info(`Analyzing ${accounts.length} accounts...`);
      
      const response = await axios.post(`${API}/analyze${useBackground ? '?background=true' : ''}`, {
        accounts: accounts,
        methods: selectedMethods,
        analysis_depth: analysisDepth,
        field_mapping: showFieldMapping ? fieldMapping : null,
        mode: mode,
        enrichment_fields: mode === 'enrichment' ? enrichmentFields : null
      });
      
      if (response.data.job_id) {
        // Has job_id - use progress tracking
        setJobId(response.data.job_id);
        setShowFieldMapping(false);
        await pollProgress(response.data.job_id);
      } else {
        // No job_id - direct results (shouldn't happen now)
        setResults(response.data.results);
        setShowFieldMapping(false);
        setAnalyzing(false);
        toast.success(`✅ Analysis Complete! Successfully analyzed ${response.data.total_processed} accounts.`, {
          duration: 5000
        });
      }
    } catch (error) {
      toast.error('Error analyzing accounts: ' + error.message);
      setAnalyzing(false);
      setAnalysisProgress(null);
    }
  };

  const handleExportCSV = () => {
    if (!results || results.length === 0) {
      toast.error('No results to export');
      return;
    }
    
    // Helper function to properly escape CSV fields
    const escapeCsvField = (field) => {
      if (field === null || field === undefined) return '';
      const stringField = String(field);
      // If field contains comma, newline, or quote, wrap in quotes and escape internal quotes
      if (stringField.includes(',') || stringField.includes('\n') || stringField.includes('"')) {
        return `"${stringField.replace(/"/g, '""')}"`;
      }
      return stringField;
    };
    
    let csv;
    if (mode === 'enrichment') {
      // CSV for enrichment - sort by SAM score
      const sortedResults = [...results].sort((a, b) => (b.sam_score || 0) - (a.sam_score || 0));
      csv = [
        ['SAM Score', 'Data Confidence', 'Priority', 'Name', 'URL', 'Founding Date', 'Founding Country', 'Headquarters', 'HQ Country', 'Description', 'Employee Count', 'Employee Range', 'Funding Data', 'Funding Stage', 'Revenue', 'Revenue Range', 'Business Type', 'Revenue Model', 'Stage', 'Method'].join(','),
        ...sortedResults.map(r => [
          escapeCsvField(r.sam_score || 'N/A'),
          escapeCsvField(r.data_confidence ? `${Math.round(r.data_confidence * 100)}%` : 'N/A'),
          escapeCsvField(getSamScoreLabel(r.sam_score)),
          escapeCsvField(r.name),
          escapeCsvField(r.url),
          escapeCsvField(r.founding_date),
          escapeCsvField(r.founding_country),
          escapeCsvField(r.headquarters),
          escapeCsvField(r.hq_country),
          escapeCsvField(r.description),
          escapeCsvField(r.employee_count),
          escapeCsvField(r.employee_range),
          escapeCsvField(r.funding_data),
          escapeCsvField(r.funding_stage),
          escapeCsvField(r.revenue),
          escapeCsvField(r.revenue_range),
          escapeCsvField(r.business_type),
          escapeCsvField(r.revenue_model),
          escapeCsvField(r.stage),
          escapeCsvField(r.method_used)
        ].join(','))
      ].join('\n');
    } else {
      // CSV for classification
      csv = [
        ['Name', 'URL', 'Region', 'Confidence', 'Method', 'Short Summary', 'Detailed Justification'].join(','),
        ...results.map(r => [
          escapeCsvField(r.name),
          escapeCsvField(r.url),
          escapeCsvField(r.region),
          escapeCsvField(r.confidence),
          escapeCsvField(r.method_used),
          escapeCsvField(r.short_justification),
          escapeCsvField(r.justification)
        ].join(','))
      ].join('\n');
    }
    
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `region-analysis-${Date.now()}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
    toast.success('CSV exported successfully!');
  };
  
  const handleExportExcel = () => {
    if (!results || results.length === 0) {
      toast.error('No results to export');
      return;
    }
    
    // Prepare data based on mode
    let excelData;
    if (mode === 'enrichment') {
      // Export enrichment data - sort by SAM score
      const sortedResults = [...results].sort((a, b) => (b.sam_score || 0) - (a.sam_score || 0));
      excelData = sortedResults.map(r => ({
        'SAM Score': r.sam_score || 'N/A',
        'Data Confidence': r.data_confidence ? `${Math.round(r.data_confidence * 100)}%` : 'N/A',
        'Priority': getSamScoreLabel(r.sam_score),
        'Company Name': r.name || '',
        'URL': r.url || '',
        'Founding Date': r.founding_date || '',
        'Founding Country': r.founding_country || '',
        'Headquarters': r.headquarters || '',
        'HQ Country': r.hq_country || '',
        'Description': r.description || '',
        'Employee Count': r.employee_count || '',
        'Employee Range': r.employee_range || '',
        'Funding Data': r.funding_data || '',
        'Funding Stage': r.funding_stage || '',
        'Revenue': r.revenue || '',
        'Revenue Range': r.revenue_range || '',
        'Business Type': r.business_type || '',
        'Revenue Model': r.revenue_model || '',
        'Stage': r.stage || '',
        'Method': r.method_used || ''
      }));
    } else {
      // Export classification data
      excelData = results.map(r => ({
        'Company Name': r.name || '',
        'URL': r.url || '',
        'Region': r.region || '',
        'Confidence': r.confidence || '',
        'Method': r.method_used || '',
        'Short Summary': r.short_justification || '',
        'Detailed Justification': r.justification || ''
      }));
    }
    
    // Create worksheet
    const ws = XLSX.utils.json_to_sheet(excelData);
    
    // Set column widths
    ws['!cols'] = [
      { wch: 30 },  // Company Name
      { wch: 40 },  // URL
      { wch: 10 },  // Region
      { wch: 12 },  // Confidence
      { wch: 30 },  // Method
      { wch: 50 },  // Short Summary
      { wch: 80 }   // Detailed Justification
    ];
    
    // Create workbook
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Region Analysis');
    
    // Generate and download
    XLSX.writeFile(wb, `region-analysis-${Date.now()}.xlsx`);
    toast.success('Excel file exported successfully!');
  };
  
  const toggleRowExpansion = (id) => {
    setExpandedRows(prev => {
      const newSet = new Set(prev);
      if (newSet.has(id)) {
        newSet.delete(id);
      } else {
        newSet.add(id);
      }
      return newSet;
    });
  };
  
  const getSamScoreBadgeColor = (score) => {
    if (!score) return 'bg-gray-400';
    if (score >= 80) return 'bg-green-500';
    if (score >= 50) return 'bg-yellow-500';
    return 'bg-gray-400';
  };
  
  const getSamScoreLabel = (score) => {
    if (!score) return 'N/A';
    if (score >= 80) return 'High Priority';
    if (score >= 50) return 'Medium Priority';
    return 'Low Priority';
  };

  const handleClearResults = async () => {
    try {
      await axios.delete(`${API}/results`);
      setResults([]);
      toast.success('Results cleared!');
    } catch (error) {
      toast.error('Error clearing results');
    }
  };
  
  const handleClearCache = async () => {
    try {
      const response = await axios.delete(`${API}/cache`);
      toast.success(response.data.message);
      await loadCacheStats();
    } catch (error) {
      toast.error('Error clearing cache');
    }
  };

  const toggleMethod = (method) => {
    setSelectedMethods(prev => 
      prev.includes(method) 
        ? prev.filter(m => m !== method)
        : [...prev, method]
    );
  };

  const getRegionBadgeColor = (region) => {
    switch(region) {
      case 'EMEA': return 'bg-gradient-to-r from-blue-500 to-cyan-500';
      case 'AMER': return 'bg-gradient-to-r from-green-500 to-emerald-500';
      case 'APAC': return 'bg-gradient-to-r from-orange-500 to-amber-500';
      default: return 'bg-gray-500';
    }
  };

  const getConfidenceBadgeColor = (confidence) => {
    switch(confidence) {
      case 'High': return 'bg-green-100 text-green-800 border-green-200';
      case 'Medium': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'Low': return 'bg-red-100 text-red-800 border-red-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-md border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-gradient-to-br from-indigo-600 to-purple-600 rounded-xl flex items-center justify-center shadow-lg">
                <Globe className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Region Classifier</h1>
                <p className="text-sm text-gray-600">AI-Powered Account Analysis</p>
              </div>
            </div>
            <div className="flex gap-2">
              <div className="flex gap-1">
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={handleExportCSV}
                  disabled={results.length === 0}
                  data-testid="export-csv-button"
                  title="Export as CSV"
                >
                  <Download className="w-4 h-4 mr-2" />
                  CSV
                </Button>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={handleExportExcel}
                  disabled={results.length === 0}
                  data-testid="export-excel-button"
                  title="Export as Excel (recommended)"
                  className="bg-green-50 hover:bg-green-100 border-green-200"
                >
                  <FileSpreadsheet className="w-4 h-4 mr-2" />
                  Excel
                </Button>
              </div>
              <Button 
                variant="outline" 
                size="sm"
                onClick={handleClearResults}
                disabled={results.length === 0}
                data-testid="clear-button"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                Clear Results
              </Button>
              {cacheStats && cacheStats.cached_entries > 0 && (
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={handleClearCache}
                  data-testid="clear-cache-button"
                  title={`${cacheStats.cached_entries} companies cached`}
                >
                  <Trash2 className="w-4 h-4 mr-2" />
                  Clear Cache ({cacheStats.cached_entries})
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <Tabs defaultValue="upload" className="space-y-6">
          <TabsList className="grid w-full max-w-md grid-cols-2 h-12">
            <TabsTrigger value="upload" className="text-base" data-testid="upload-tab">
              <Upload className="w-4 h-4 mr-2" />
              Upload & Analyze
            </TabsTrigger>
            <TabsTrigger value="results" className="text-base" data-testid="results-tab">
              <Sparkles className="w-4 h-4 mr-2" />
              Results ({results.length})
            </TabsTrigger>
          </TabsList>

          <TabsContent value="upload" className="space-y-6">
            {/* Mode Selector */}
            <Card className="border-2 border-purple-100 shadow-lg">
              <CardHeader className="bg-gradient-to-r from-purple-50 to-pink-50 border-b">
                <CardTitle>Select Mode</CardTitle>
                <CardDescription>
                  Choose what you want to do with your data
                </CardDescription>
              </CardHeader>
              <CardContent className="pt-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div 
                    className={`p-6 rounded-lg border-2 cursor-pointer transition-all ${
                      mode === 'classification' 
                        ? 'border-indigo-500 bg-indigo-50 shadow-md' 
                        : 'border-gray-200 hover:border-indigo-300'
                    }`}
                    onClick={() => setMode('classification')}
                    data-testid="mode-classification"
                  >
                    <div className="flex items-center gap-3 mb-2">
                      <Globe className="w-6 h-6 text-indigo-600" />
                      <h3 className="text-lg font-bold">Region Classification</h3>
                    </div>
                    <p className="text-sm text-gray-600">
                      Identify where companies are headquartered (EMEA, AMER, APAC) with detailed justifications
                    </p>
                  </div>
                  
                  <div 
                    className={`p-6 rounded-lg border-2 cursor-pointer transition-all ${
                      mode === 'enrichment' 
                        ? 'border-emerald-500 bg-emerald-50 shadow-md' 
                        : 'border-gray-200 hover:border-emerald-300'
                    }`}
                    onClick={() => setMode('enrichment')}
                    data-testid="mode-enrichment"
                  >
                    <div className="flex items-center gap-3 mb-2">
                      <FileSpreadsheet className="w-6 h-6 text-emerald-600" />
                      <h3 className="text-lg font-bold">Company Enrichment</h3>
                    </div>
                    <p className="text-sm text-gray-600">
                      Enrich companies with founding date, revenue, employees, funding stage, and more
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Column Customization for Enrichment Mode */}
            {mode === 'enrichment' && (
              <Card className="border-2 border-emerald-100 shadow-lg">
                <CardHeader className="bg-gradient-to-r from-emerald-50 to-teal-50 border-b">
                  <CardTitle className="flex items-center gap-2">
                    <Settings className="w-5 h-5" />
                    Customize Columns
                  </CardTitle>
                  <CardDescription>
                    Select which enrichment fields to display in the results table
                  </CardDescription>
                </CardHeader>
                <CardContent className="pt-6">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-founding"
                        checked={visibleEnrichmentColumns.founding}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, founding: checked})}
                      />
                      <Label htmlFor="col-founding" className="text-sm cursor-pointer">
                        Founding Info
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-headquarters"
                        checked={visibleEnrichmentColumns.headquarters}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, headquarters: checked})}
                      />
                      <Label htmlFor="col-headquarters" className="text-sm cursor-pointer">
                        Headquarters
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-employees"
                        checked={visibleEnrichmentColumns.employees}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, employees: checked})}
                      />
                      <Label htmlFor="col-employees" className="text-sm cursor-pointer">
                        Employees
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-revenue"
                        checked={visibleEnrichmentColumns.revenue}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, revenue: checked})}
                      />
                      <Label htmlFor="col-revenue" className="text-sm cursor-pointer">
                        Revenue
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-business-type"
                        checked={visibleEnrichmentColumns.business_type}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, business_type: checked})}
                      />
                      <Label htmlFor="col-business-type" className="text-sm cursor-pointer">
                        Business Type
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-revenue-model"
                        checked={visibleEnrichmentColumns.revenue_model}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, revenue_model: checked})}
                      />
                      <Label htmlFor="col-revenue-model" className="text-sm cursor-pointer">
                        Revenue Model
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-funding"
                        checked={visibleEnrichmentColumns.funding}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, funding: checked})}
                      />
                      <Label htmlFor="col-funding" className="text-sm cursor-pointer">
                        Funding
                      </Label>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Checkbox 
                        id="col-description"
                        checked={visibleEnrichmentColumns.description}
                        onCheckedChange={(checked) => setVisibleEnrichmentColumns({...visibleEnrichmentColumns, description: checked})}
                      />
                      <Label htmlFor="col-description" className="text-sm cursor-pointer">
                        Description
                      </Label>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Settings Card */}
            <Card className="border-2 border-indigo-100 shadow-lg">
              <CardHeader className="bg-gradient-to-r from-indigo-50 to-purple-50 border-b">
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Settings className="w-5 h-5" />
                      Analysis Settings
                    </CardTitle>
                    <CardDescription>
                      Configure your analysis methods and depth
                    </CardDescription>
                  </div>
                  <div className="text-right">
                    <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                      ⚡ Optimized
                    </Badge>
                    {cacheStats && cacheStats.cached_entries > 0 && (
                      <p className="text-xs text-gray-600 mt-1">
                        {cacheStats.cached_entries} cached
                      </p>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-6 space-y-6">
                <div className="space-y-3">
                  <Label className="text-base font-semibold">Detection Methods</Label>
                  <div className="grid gap-4">
                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-gray-200 hover:border-indigo-300 transition-colors">
                      <Checkbox 
                        id="domain"
                        checked={selectedMethods.includes('domain')}
                        onCheckedChange={() => toggleMethod('domain')}
                        data-testid="method-domain"
                      />
                      <div className="flex-1">
                        <Label htmlFor="domain" className="text-base font-medium cursor-pointer">
                          Domain-Based Logic
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Fast analysis using domain extensions (.uk, .jp, .com, etc.)
                        </p>
                      </div>
                    </div>
                    
                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-indigo-200 bg-indigo-50/50 hover:border-indigo-300 transition-colors">
                      <Checkbox 
                        id="ai_claude"
                        checked={selectedMethods.includes('ai_claude')}
                        onCheckedChange={() => toggleMethod('ai_claude')}
                        data-testid="method-claude"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_claude" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Brain className="w-4 h-4" />
                          AI Analysis - Claude Sonnet 4
                          <Badge variant="secondary" className="ml-2">Recommended</Badge>
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Advanced AI-powered analysis with detailed reasoning
                        </p>
                      </div>
                    </div>
                    
                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-purple-200 bg-purple-50/50 hover:border-purple-300 transition-colors">
                      <Checkbox 
                        id="ai_gemini"
                        checked={selectedMethods.includes('ai_gemini')}
                        onCheckedChange={() => toggleMethod('ai_gemini')}
                        data-testid="method-gemini"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_gemini" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Sparkles className="w-4 h-4" />
                          AI Analysis - Gemini 2.5 Pro
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Google's latest AI model for comprehensive analysis
                        </p>
                      </div>
                    </div>
                    
                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-emerald-200 bg-emerald-50/50 hover:border-emerald-300 transition-colors">
                      <Checkbox 
                        id="ai_claude_research"
                        checked={selectedMethods.includes('ai_claude_research')}
                        onCheckedChange={() => toggleMethod('ai_claude_research')}
                        data-testid="method-claude-research"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_claude_research" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Globe className="w-4 h-4" />
                          AI + Web Research - Claude Sonnet 4
                          <Badge variant="secondary" className="ml-2 bg-emerald-100">New</Badge>
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Scrapes company website for real context before AI analysis
                        </p>
                      </div>
                    </div>
                    
                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-teal-200 bg-teal-50/50 hover:border-teal-300 transition-colors">
                      <Checkbox
                        id="ai_gemini_research"
                        checked={selectedMethods.includes('ai_gemini_research')}
                        onCheckedChange={() => toggleMethod('ai_gemini_research')}
                        data-testid="method-gemini-research"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_gemini_research" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Globe className="w-4 h-4" />
                          AI + Web Research - Gemini 2.5 Pro
                          <Badge variant="secondary" className="ml-2 bg-teal-100">New</Badge>
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Combines Gemini AI with live website scraping
                        </p>
                      </div>
                    </div>

                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-blue-200 bg-blue-50/50 hover:border-blue-300 transition-colors">
                      <Checkbox
                        id="ai_openai"
                        checked={selectedMethods.includes('ai_openai')}
                        onCheckedChange={() => toggleMethod('ai_openai')}
                        data-testid="method-openai"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_openai" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Brain className="w-4 h-4" />
                          AI Analysis - ChatGPT (GPT-4o)
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          OpenAI's GPT-4o for comprehensive analysis
                        </p>
                      </div>
                    </div>

                    <div className="flex items-start space-x-3 p-4 rounded-lg border-2 border-cyan-200 bg-cyan-50/50 hover:border-cyan-300 transition-colors">
                      <Checkbox
                        id="ai_openai_research"
                        checked={selectedMethods.includes('ai_openai_research')}
                        onCheckedChange={() => toggleMethod('ai_openai_research')}
                        data-testid="method-openai-research"
                      />
                      <div className="flex-1">
                        <Label htmlFor="ai_openai_research" className="text-base font-medium cursor-pointer flex items-center gap-2">
                          <Globe className="w-4 h-4" />
                          AI + Web Research - ChatGPT (GPT-4o)
                          <Badge variant="secondary" className="ml-2 bg-cyan-100">New</Badge>
                        </Label>
                        <p className="text-sm text-gray-600 mt-1">
                          Combines GPT-4o with live website scraping
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  <Label htmlFor="depth" className="text-base font-semibold">Analysis Depth</Label>
                  <Select value={analysisDepth} onValueChange={setAnalysisDepth}>
                    <SelectTrigger id="depth" className="h-12" data-testid="depth-selector">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="light">Light - Quick Analysis</SelectItem>
                      <SelectItem value="medium">Medium - Balanced (Recommended)</SelectItem>
                      <SelectItem value="deep">Deep - Comprehensive Analysis</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </CardContent>
            </Card>

            {/* Upload Card */}
            <Card className="border-2 border-blue-100 shadow-lg">
              <CardHeader className="bg-gradient-to-r from-blue-50 to-cyan-50 border-b">
                <CardTitle>Upload Accounts</CardTitle>
                <CardDescription>
                  Upload a CSV or Excel file with account names and URLs
                </CardDescription>
              </CardHeader>
              <CardContent className="pt-6 space-y-6">
                <div className="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center hover:border-indigo-400 transition-colors">
                  <Input
                    type="file"
                    accept=".csv,.xlsx,.xls"
                    onChange={handleFileUpload}
                    className="hidden"
                    id="file-upload"
                    disabled={loading}
                    data-testid="file-input"
                  />
                  <Label htmlFor="file-upload" className="cursor-pointer">
                    <div className="flex flex-col items-center gap-3">
                      <Upload className="w-12 h-12 text-indigo-600" />
                      <div>
                        <p className="text-lg font-semibold text-gray-900">
                          {file ? file.name : 'Click to upload or drag and drop'}
                        </p>
                        <p className="text-sm text-gray-600 mt-1">
                          CSV or Excel files (up to 100MB, any number of accounts)
                        </p>
                        <p className="text-xs text-gray-500 mt-1">
                          💡 Large files (100+ accounts) automatically use background processing
                        </p>
                      </div>
                    </div>
                  </Label>
                </div>

                {/* Manual Entry */}
                <div className="pt-4 border-t">
                  <p className="text-sm font-semibold text-gray-700 mb-3">Or add manually:</p>
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-3">
                    <p className="text-xs text-blue-800">
                      💡 <span className="font-semibold">Flexible Input:</span> Provide either <strong>Company Name</strong> OR <strong>Domain/URL</strong> (or both). 
                      If only domain is provided, company name will be auto-extracted.
                    </p>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <Input 
                      placeholder="Company Name (or leave blank if providing domain)"
                      value={manualName}
                      onChange={(e) => setManualName(e.target.value)}
                      data-testid="manual-name-input"
                    />
                    <Input 
                      placeholder="Domain/URL (e.g., example.com or https://example.com)"
                      value={manualUrl}
                      onChange={(e) => setManualUrl(e.target.value)}
                      data-testid="manual-url-input"
                    />
                  </div>
                  <Button 
                    onClick={handleManualAdd} 
                    className="mt-3 w-full"
                    variant="outline"
                    data-testid="add-manual-button"
                  >
                    Add Account
                  </Button>
                </div>

                {/* Field Mapping */}
                {showFieldMapping && columns.length > 0 && (
                  <div className="pt-4 border-t">
                    <div className="bg-indigo-50 border-2 border-indigo-200 rounded-lg p-4 mb-4">
                      <h3 className="text-sm font-bold text-indigo-900 mb-3 flex items-center gap-2">
                        <Settings className="w-4 h-4" />
                        Map Your Data Fields
                      </h3>
                      <p className="text-xs text-gray-700 mb-3">
                        💡 <strong>Flexible mapping:</strong> Provide either Company Name OR URL column (or both). If only URL is provided, company names will be auto-extracted from domains.
                      </p>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div>
                          <Label className="text-xs font-semibold">Company Name (or leave unmapped if you have URL)</Label>
                          <Select value={fieldMapping.name || ''} onValueChange={(val) => setFieldMapping({...fieldMapping, name: val})}>
                            <SelectTrigger className="h-9 text-sm" data-testid="field-name">
                              <SelectValue placeholder="Select column or skip" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="__none__">Not used</SelectItem>
                              {columns.map(col => (
                                <SelectItem key={col} value={col}>{col}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label className="text-xs font-semibold">Domain/URL (or leave unmapped if you have Name)</Label>
                          <Select value={fieldMapping.url || ''} onValueChange={(val) => setFieldMapping({...fieldMapping, url: val || null})}>
                            <SelectTrigger className="h-9 text-sm" data-testid="field-url">
                              <SelectValue placeholder="Select column or skip" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="__none__">Not used</SelectItem>
                              {columns.map(col => (
                                <SelectItem key={col} value={col}>{col}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label className="text-xs font-semibold">Domain (Optional)</Label>
                          <Select value={fieldMapping.domain || ''} onValueChange={(val) => setFieldMapping({...fieldMapping, domain: val || null})}>
                            <SelectTrigger className="h-9 text-sm" data-testid="field-domain">
                              <SelectValue placeholder="Not used" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="__none__">Not used</SelectItem>
                              {columns.map(col => (
                                <SelectItem key={col} value={col}>{col}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label className="text-xs font-semibold">Headquarters (Optional)</Label>
                          <Select value={fieldMapping.headquarters || ''} onValueChange={(val) => setFieldMapping({...fieldMapping, headquarters: val || null})}>
                            <SelectTrigger className="h-9 text-sm" data-testid="field-headquarters">
                              <SelectValue placeholder="Not used" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="__none__">Not used</SelectItem>
                              {columns.map(col => (
                                <SelectItem key={col} value={col}>{col}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label className="text-xs font-semibold">Employees (Optional)</Label>
                          <Select value={fieldMapping.employees || ''} onValueChange={(val) => setFieldMapping({...fieldMapping, employees: val || null})}>
                            <SelectTrigger className="h-9 text-sm" data-testid="field-employees">
                              <SelectValue placeholder="Not used" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="__none__">Not used</SelectItem>
                              {columns.map(col => (
                                <SelectItem key={col} value={col}>{col}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Accounts Preview */}
                {accounts.length > 0 && (
                  <div className="pt-4 border-t">
                    <p className="text-sm font-semibold text-gray-700 mb-3">
                      {accounts.length} accounts loaded
                    </p>
                    <div className="max-h-40 overflow-y-auto space-y-2">
                      {accounts.slice(0, 5).map((acc, idx) => (
                        <div key={idx} className="text-sm p-2 bg-gray-50 rounded border">
                          <span className="font-medium">{acc[fieldMapping.name] || Object.values(acc)[0]}</span>
                          <span className="text-gray-600 ml-2">- {acc[fieldMapping.url] || Object.values(acc)[1]}</span>
                        </div>
                      ))}
                      {accounts.length > 5 && (
                        <p className="text-xs text-gray-600 text-center">...and {accounts.length - 5} more</p>
                      )}
                    </div>
                  </div>
                )}

                {/* Progress Indicator */}
                {analysisProgress && (
                  <div className="p-6 bg-gradient-to-br from-indigo-50 to-purple-50 border-2 border-indigo-300 rounded-xl shadow-lg animate-pulse">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-indigo-600"></div>
                        <span className="text-base font-bold text-indigo-900">
                          {analysisProgress.message}
                        </span>
                      </div>
                      <span className="text-xl font-extrabold text-indigo-600">
                        {analysisProgress.percentage}%
                      </span>
                    </div>
                    <div className="w-full bg-indigo-200 rounded-full h-4 overflow-hidden shadow-inner">
                      <div 
                        className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 h-4 rounded-full transition-all duration-500 animate-gradient"
                        style={{ width: `${analysisProgress.percentage}%` }}
                      />
                    </div>
                    <div className="flex items-center justify-between mt-3">
                      <p className="text-sm font-semibold text-gray-700">
                        {analysisProgress.processed} of {analysisProgress.total} accounts analyzed
                      </p>
                      <p className="text-xs text-gray-500">
                        {analysisProgress.total - analysisProgress.processed} remaining
                      </p>
                    </div>
                  </div>
                )}

                <Button 
                  onClick={handleAnalyze}
                  disabled={accounts.length === 0 || analyzing}
                  className="w-full h-12 text-base bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700"
                  data-testid="analyze-button"
                >
                  {analyzing ? (
                    <>
                      <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-2"></div>
                      {analysisProgress ? `Processing... ${analysisProgress.percentage}%` : 'Starting...'}
                    </>
                  ) : (
                    <>
                      <Brain className="w-5 h-5 mr-2" />
                      Analyze {accounts.length} Account{accounts.length !== 1 ? 's' : ''}
                    </>
                  )}
                </Button>
                
                {accounts.length > 20 && !analyzing && (
                  <p className="text-xs text-blue-700 bg-blue-50 p-3 rounded-lg border border-blue-200 flex items-center gap-2">
                    <Sparkles className="w-4 h-4" />
                    <span>Progress tracking enabled for {accounts.length} accounts. You'll see real-time updates and a completion notification.</span>
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="results">
            <Card className="border-2 border-emerald-100 shadow-lg">
              <CardHeader className="bg-gradient-to-r from-emerald-50 to-teal-50 border-b">
                <CardTitle>Analysis Results</CardTitle>
                <CardDescription>
                  {results.length} accounts analyzed
                </CardDescription>
              </CardHeader>
              <CardContent className="pt-6">
                {results.length === 0 ? (
                  <div className="text-center py-12">
                    <Globe className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                    <p className="text-gray-600">No results yet. Upload and analyze accounts to see results.</p>
                  </div>
                ) : mode === 'enrichment' ? (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="font-bold">SAM Score</TableHead>
                          <TableHead className="font-bold">Company</TableHead>
                          <TableHead className="font-bold">URL</TableHead>
                          {visibleEnrichmentColumns.description && <TableHead className="font-bold">Description</TableHead>}
                          {visibleEnrichmentColumns.founding && <TableHead className="font-bold">Founding</TableHead>}
                          {visibleEnrichmentColumns.headquarters && <TableHead className="font-bold">Headquarters</TableHead>}
                          {visibleEnrichmentColumns.employees && <TableHead className="font-bold">Employees</TableHead>}
                          {visibleEnrichmentColumns.revenue && <TableHead className="font-bold">Revenue</TableHead>}
                          {visibleEnrichmentColumns.revenue_model && <TableHead className="font-bold">Revenue Model</TableHead>}
                          {visibleEnrichmentColumns.business_type && <TableHead className="font-bold">Business Type</TableHead>}
                          {visibleEnrichmentColumns.funding && <TableHead className="font-bold">Funding</TableHead>}
                          <TableHead className="font-bold">Method</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {results
                          .sort((a, b) => (b.sam_score || 0) - (a.sam_score || 0))
                          .map((result) => (
                          <React.Fragment key={result.id}>
                            <TableRow 
                              className="cursor-pointer hover:bg-gray-50" 
                              onClick={() => toggleRowExpansion(result.id)}
                              data-testid="result-row"
                            >
                              <TableCell>
                                <div className="flex flex-col items-center gap-1">
                                  <Badge className={`${getSamScoreBadgeColor(result.sam_score)} text-white border-0 px-3 py-1`}>
                                    {result.sam_score || 'N/A'}
                                  </Badge>
                                  <span className="text-xs text-gray-600">{getSamScoreLabel(result.sam_score)}</span>
                                  {result.data_confidence && (
                                    <span className="text-xs text-gray-500">
                                      {Math.round(result.data_confidence * 100)}% data
                                    </span>
                                  )}
                                </div>
                              </TableCell>
                              <TableCell className="font-medium">{result.name}</TableCell>
                              <TableCell className="text-sm text-gray-600 max-w-xs truncate">
                                {result.url || <span className="italic text-gray-400">No URL</span>}
                              </TableCell>
                              {visibleEnrichmentColumns.description && (
                                <TableCell className="text-sm max-w-md">
                                  <div className="flex items-start gap-2">
                                    <span className="flex-1 line-clamp-2">
                                      {result.description && result.description !== 'Unknown' 
                                        ? result.description 
                                        : <span className="italic text-gray-400">No description</span>
                                      }
                                    </span>
                                    {result.description && result.description !== 'Unknown' && result.description.length > 100 && (
                                      <button 
                                        className="text-indigo-600 hover:text-indigo-800 text-xs font-medium whitespace-nowrap"
                                      >
                                        {expandedRows.has(result.id) ? '▲' : '▼'}
                                      </button>
                                    )}
                                  </div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.founding && (
                                <TableCell className="text-sm">
                                  <div>{result.founding_date || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.founding_country || ''}</div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.headquarters && (
                                <TableCell className="text-sm">
                                  <div>{result.headquarters || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.hq_country || ''}</div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.employees && (
                                <TableCell className="text-sm">
                                  <div>{result.employee_count || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.employee_range || ''}</div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.revenue && (
                                <TableCell className="text-sm">
                                  <div>{result.revenue || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.revenue_range || ''}</div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.revenue_model && (
                                <TableCell className="text-sm">
                                  {result.revenue_model || '-'}
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.business_type && (
                                <TableCell className="text-sm">
                                  <div>{result.business_type || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.stage || ''}</div>
                                </TableCell>
                              )}
                              {visibleEnrichmentColumns.funding && (
                                <TableCell className="text-sm">
                                  <div>{result.funding_stage || '-'}</div>
                                  <div className="text-xs text-gray-500">{result.funding_data || ''}</div>
                                </TableCell>
                              )}
                              <TableCell className="text-sm">{result.method_used}</TableCell>
                            </TableRow>
                            {expandedRows.has(result.id) && (
                              <TableRow>
                                <TableCell colSpan={20} className="bg-indigo-50/50 border-l-4 border-indigo-500">
                                  <div className="p-4 space-y-4">
                                    {/* SAM Score Breakdown */}
                                    {result.sam_score_breakdown && (
                                      <div className="bg-white p-4 rounded-lg border-2 border-indigo-200">
                                        <h4 className="text-base font-bold text-indigo-900 mb-3 flex items-center gap-2">
                                          🎯 SAM Score Breakdown
                                          <span className="text-2xl font-bold text-indigo-600">{result.sam_score}</span>
                                        </h4>
                                        <div className="grid grid-cols-3 gap-4">
                                          <div className="bg-blue-50 p-3 rounded">
                                            <div className="text-xs font-semibold text-blue-900 mb-1">Scale (40%)</div>
                                            <div className="text-lg font-bold text-blue-700">{result.sam_score_breakdown.scale}</div>
                                            <div className="text-xs text-blue-600 mt-1">
                                              Revenue: {result.sam_score_breakdown.scale_components?.revenue} | 
                                              Funding: {result.sam_score_breakdown.scale_components?.funding} | 
                                              Employees: {result.sam_score_breakdown.scale_components?.employees}
                                            </div>
                                          </div>
                                          <div className="bg-purple-50 p-3 rounded">
                                            <div className="text-xs font-semibold text-purple-900 mb-1">Dev Intensity (35%)</div>
                                            <div className="text-lg font-bold text-purple-700">{result.sam_score_breakdown.dev_intensity}</div>
                                            <div className="text-xs text-purple-600 mt-1">
                                              Business: {result.sam_score_breakdown.dev_intensity_components?.business_type} | 
                                              Model: {result.sam_score_breakdown.dev_intensity_components?.revenue_model} | 
                                              Tech: {result.sam_score_breakdown.dev_intensity_components?.tech_keywords}
                                            </div>
                                          </div>
                                          <div className="bg-green-50 p-3 rounded">
                                            <div className="text-xs font-semibold text-green-900 mb-1">Growth (25%)</div>
                                            <div className="text-lg font-bold text-green-700">{result.sam_score_breakdown.growth}</div>
                                            <div className="text-xs text-green-600 mt-1">
                                              Stage: {result.sam_score_breakdown.growth_components?.stage} | 
                                              Funding: {result.sam_score_breakdown.growth_components?.funding_momentum}
                                            </div>
                                          </div>
                                        </div>
                                      </div>
                                    )}
                                    
                                    <div>
                                      <h4 className="text-sm font-bold text-indigo-900 mb-2">📝 Full Description:</h4>
                                      <p className="text-sm text-gray-800 leading-relaxed">
                                        {result.description && result.description !== 'Unknown' 
                                          ? result.description 
                                          : 'No description available'}
                                      </p>
                                    </div>
                                    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 pt-3 border-t">
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">Founded</h4>
                                        <p className="text-sm text-gray-800">{result.founding_date || 'N/A'} {result.founding_country && `(${result.founding_country})`}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">Headquarters</h4>
                                        <p className="text-sm text-gray-800">{result.headquarters || 'N/A'} {result.hq_country && `(${result.hq_country})`}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">Employees</h4>
                                        <p className="text-sm text-gray-800">{result.employee_count || result.employee_range || 'N/A'}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">💰 Revenue Model</h4>
                                        <p className="text-sm text-gray-800 font-medium">{result.revenue_model || 'N/A'}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">Revenue</h4>
                                        <p className="text-sm text-gray-800">{result.revenue || result.revenue_range || 'N/A'}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">Business Type</h4>
                                        <p className="text-sm text-gray-800">{result.business_type || 'N/A'} {result.stage && `(${result.stage})`}</p>
                                      </div>
                                      <div>
                                        <h4 className="text-xs font-bold text-gray-700 mb-1">💵 Funding</h4>
                                        <p className="text-sm text-gray-800">
                                          <span className="font-medium">Stage:</span> {result.funding_stage || 'N/A'}<br/>
                                          {result.funding_data && result.funding_data !== 'Unknown' && (
                                            <><span className="font-medium">Data:</span> {result.funding_data}</>
                                          )}
                                        </p>
                                      </div>
                                    </div>
                                  </div>
                                </TableCell>
                              </TableRow>
                            )}
                          </React.Fragment>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="font-bold">Company</TableHead>
                          <TableHead className="font-bold">URL</TableHead>
                          <TableHead className="font-bold">Region</TableHead>
                          <TableHead className="font-bold">Confidence</TableHead>
                          <TableHead className="font-bold">Method</TableHead>
                          <TableHead className="font-bold">Summary</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {results.map((result) => (
                          <React.Fragment key={result.id}>
                            <TableRow 
                              className="cursor-pointer hover:bg-gray-50" 
                              onClick={() => toggleRowExpansion(result.id)}
                              data-testid="result-row"
                            >
                              <TableCell className="font-medium">{result.name}</TableCell>
                              <TableCell className="text-sm text-gray-600 max-w-xs truncate">
                                {result.url || <span className="italic text-gray-400">No URL</span>}
                              </TableCell>
                              <TableCell>
                                <Badge className={`${getRegionBadgeColor(result.region)} text-white border-0`}>
                                  {result.region}
                                </Badge>
                              </TableCell>
                              <TableCell>
                                <Badge variant="outline" className={getConfidenceBadgeColor(result.confidence)}>
                                  {result.confidence}
                                </Badge>
                              </TableCell>
                              <TableCell className="text-sm">{result.method_used}</TableCell>
                              <TableCell className="text-sm text-gray-700">
                                <div className="flex items-start gap-2">
                                  <span className="flex-1">{result.short_justification || result.justification?.substring(0, 100) + '...'}</span>
                                  {result.justification && (
                                    <button 
                                      className="text-indigo-600 hover:text-indigo-800 text-xs font-medium whitespace-nowrap"
                                      data-testid="expand-button"
                                    >
                                      {expandedRows.has(result.id) ? '▲ Less' : '▼ More'}
                                    </button>
                                  )}
                                </div>
                              </TableCell>
                            </TableRow>
                            {expandedRows.has(result.id) && result.justification && (
                              <TableRow>
                                <TableCell colSpan={6} className="bg-indigo-50/50 border-l-4 border-indigo-500">
                                  <div className="p-4">
                                    <h4 className="text-sm font-bold text-indigo-900 mb-2">Detailed Justification:</h4>
                                    <p className="text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">
                                      {result.justification}
                                    </p>
                                  </div>
                                </TableCell>
                              </TableRow>
                            )}
                          </React.Fragment>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;