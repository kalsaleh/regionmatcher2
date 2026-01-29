/**
 * Results Table Component
 * Displays analysis results in a table format
 */
import React, { useState } from 'react';
import { Globe } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

const getRegionBadgeColor = (region) => {
  switch (region) {
    case 'EMEA': return 'bg-gradient-to-r from-blue-500 to-cyan-500';
    case 'AMER': return 'bg-gradient-to-r from-green-500 to-emerald-500';
    case 'APAC': return 'bg-gradient-to-r from-orange-500 to-amber-500';
    default: return 'bg-gray-500';
  }
};

const getConfidenceBadgeColor = (confidence) => {
  switch (confidence) {
    case 'High': return 'bg-green-100 text-green-800 border-green-200';
    case 'Medium': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
    case 'Low': return 'bg-red-100 text-red-800 border-red-200';
    default: return 'bg-gray-100 text-gray-800 border-gray-200';
  }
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

const ClassificationResults = ({ results }) => {
  const [expandedRows, setExpandedRows] = useState(new Set());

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

  return (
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
                  <span className="flex-1">
                    {result.short_justification || result.justification?.substring(0, 100) + '...'}
                  </span>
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
  );
};

const EnrichmentResults = ({ results, visibleColumns }) => {
  const [expandedRows, setExpandedRows] = useState(new Set());
  const sortedResults = [...results].sort((a, b) => (b.sam_score || 0) - (a.sam_score || 0));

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

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="font-bold">SAM Score</TableHead>
          <TableHead className="font-bold">Company</TableHead>
          <TableHead className="font-bold">URL</TableHead>
          {visibleColumns.description && <TableHead className="font-bold">Description</TableHead>}
          {visibleColumns.founding && <TableHead className="font-bold">Founding</TableHead>}
          {visibleColumns.headquarters && <TableHead className="font-bold">Headquarters</TableHead>}
          {visibleColumns.employees && <TableHead className="font-bold">Employees</TableHead>}
          {visibleColumns.revenue && <TableHead className="font-bold">Revenue</TableHead>}
          {visibleColumns.revenue_model && <TableHead className="font-bold">Revenue Model</TableHead>}
          {visibleColumns.business_type && <TableHead className="font-bold">Business Type</TableHead>}
          {visibleColumns.funding && <TableHead className="font-bold">Funding</TableHead>}
          <TableHead className="font-bold">Method</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {sortedResults.map((result) => (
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
              {visibleColumns.description && (
                <TableCell className="text-sm max-w-md">
                  <span className="line-clamp-2">
                    {result.description && result.description !== 'Unknown'
                      ? result.description
                      : <span className="italic text-gray-400">No description</span>
                    }
                  </span>
                </TableCell>
              )}
              {visibleColumns.founding && (
                <TableCell className="text-sm">
                  <div>{result.founding_date || '-'}</div>
                  <div className="text-xs text-gray-500">{result.founding_country || ''}</div>
                </TableCell>
              )}
              {visibleColumns.headquarters && (
                <TableCell className="text-sm">
                  <div>{result.headquarters || '-'}</div>
                  <div className="text-xs text-gray-500">{result.hq_country || ''}</div>
                </TableCell>
              )}
              {visibleColumns.employees && (
                <TableCell className="text-sm">
                  <div>{result.employee_count || '-'}</div>
                  <div className="text-xs text-gray-500">{result.employee_range || ''}</div>
                </TableCell>
              )}
              {visibleColumns.revenue && (
                <TableCell className="text-sm">
                  <div>{result.revenue || '-'}</div>
                  <div className="text-xs text-gray-500">{result.revenue_range || ''}</div>
                </TableCell>
              )}
              {visibleColumns.revenue_model && (
                <TableCell className="text-sm">{result.revenue_model || '-'}</TableCell>
              )}
              {visibleColumns.business_type && (
                <TableCell className="text-sm">
                  <div>{result.business_type || '-'}</div>
                  <div className="text-xs text-gray-500">{result.stage || ''}</div>
                </TableCell>
              )}
              {visibleColumns.funding && (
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
                    {result.sam_score_breakdown && (
                      <div className="bg-white p-4 rounded-lg border-2 border-indigo-200">
                        <h4 className="text-base font-bold text-indigo-900 mb-3 flex items-center gap-2">
                          SAM Score Breakdown
                          <span className="text-2xl font-bold text-indigo-600">{result.sam_score}</span>
                        </h4>
                        <div className="grid grid-cols-3 gap-4">
                          <div className="bg-blue-50 p-3 rounded">
                            <div className="text-xs font-semibold text-blue-900 mb-1">Scale (40%)</div>
                            <div className="text-lg font-bold text-blue-700">{result.sam_score_breakdown.scale}</div>
                          </div>
                          <div className="bg-purple-50 p-3 rounded">
                            <div className="text-xs font-semibold text-purple-900 mb-1">Dev Intensity (35%)</div>
                            <div className="text-lg font-bold text-purple-700">{result.sam_score_breakdown.dev_intensity}</div>
                          </div>
                          <div className="bg-green-50 p-3 rounded">
                            <div className="text-xs font-semibold text-green-900 mb-1">Growth (25%)</div>
                            <div className="text-lg font-bold text-green-700">{result.sam_score_breakdown.growth}</div>
                          </div>
                        </div>
                      </div>
                    )}
                    <div>
                      <h4 className="text-sm font-bold text-indigo-900 mb-2">Full Description:</h4>
                      <p className="text-sm text-gray-800 leading-relaxed">
                        {result.description && result.description !== 'Unknown'
                          ? result.description
                          : 'No description available'}
                      </p>
                    </div>
                  </div>
                </TableCell>
              </TableRow>
            )}
          </React.Fragment>
        ))}
      </TableBody>
    </Table>
  );
};

const ResultsTable = ({ results, mode, visibleEnrichmentColumns }) => {
  if (results.length === 0) {
    return (
      <Card className="border-2 border-emerald-100 shadow-lg">
        <CardHeader className="bg-gradient-to-r from-emerald-50 to-teal-50 border-b">
          <CardTitle>Analysis Results</CardTitle>
          <CardDescription>0 accounts analyzed</CardDescription>
        </CardHeader>
        <CardContent className="pt-6">
          <div className="text-center py-12">
            <Globe className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-600">No results yet. Upload and analyze accounts to see results.</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-2 border-emerald-100 shadow-lg">
      <CardHeader className="bg-gradient-to-r from-emerald-50 to-teal-50 border-b">
        <CardTitle>Analysis Results</CardTitle>
        <CardDescription>{results.length} accounts analyzed</CardDescription>
      </CardHeader>
      <CardContent className="pt-6">
        <div className="overflow-x-auto">
          {mode === 'enrichment' ? (
            <EnrichmentResults results={results} visibleColumns={visibleEnrichmentColumns} />
          ) : (
            <ClassificationResults results={results} />
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default ResultsTable;
