/**
 * Mode Selector Component
 * Allows users to choose between Classification and Enrichment modes
 */
import React from 'react';
import { Globe, FileSpreadsheet } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

const ModeSelector = ({ mode, onModeChange }) => {
  return (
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
            onClick={() => onModeChange('classification')}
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
            onClick={() => onModeChange('enrichment')}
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
  );
};

export default ModeSelector;
