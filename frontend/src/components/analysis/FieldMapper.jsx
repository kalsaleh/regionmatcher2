/**
 * Field Mapper Component
 * Allows users to map CSV columns to expected fields
 */
import React from 'react';
import { Settings } from 'lucide-react';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

const FieldMapper = ({ columns, fieldMapping, onFieldMappingChange }) => {
  const handleChange = (field, value) => {
    onFieldMappingChange({
      ...fieldMapping,
      [field]: value === '__none__' ? null : value
    });
  };

  const fields = [
    {
      id: 'name',
      label: 'Company Name (or leave unmapped if you have URL)',
      placeholder: 'Select column or skip'
    },
    {
      id: 'url',
      label: 'Domain/URL (or leave unmapped if you have Name)',
      placeholder: 'Select column or skip'
    },
    {
      id: 'domain',
      label: 'Domain (Optional)',
      placeholder: 'Not used'
    },
    {
      id: 'headquarters',
      label: 'Headquarters (Optional)',
      placeholder: 'Not used'
    },
    {
      id: 'employees',
      label: 'Employees (Optional)',
      placeholder: 'Not used'
    }
  ];

  return (
    <div className="pt-4 border-t">
      <div className="bg-indigo-50 border-2 border-indigo-200 rounded-lg p-4 mb-4">
        <h3 className="text-sm font-bold text-indigo-900 mb-3 flex items-center gap-2">
          <Settings className="w-4 h-4" />
          Map Your Data Fields
        </h3>
        <p className="text-xs text-gray-700 mb-3">
          <strong>Flexible mapping:</strong> Provide either Company Name OR URL column (or both).
          If only URL is provided, company names will be auto-extracted from domains.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {fields.map((field) => (
            <div key={field.id}>
              <Label className="text-xs font-semibold">{field.label}</Label>
              <Select
                value={fieldMapping[field.id] || ''}
                onValueChange={(val) => handleChange(field.id, val)}
              >
                <SelectTrigger className="h-9 text-sm" data-testid={`field-${field.id}`}>
                  <SelectValue placeholder={field.placeholder} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__none__">Not used</SelectItem>
                  {columns.map(col => (
                    <SelectItem key={col} value={col}>{col}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default FieldMapper;
