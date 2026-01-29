/**
 * Custom hook for managing file uploads
 */
import { useState, useCallback } from 'react';
import { toast } from 'sonner';
import * as api from '../services/api';

export const useFileUpload = () => {
  const [file, setFile] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [columns, setColumns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fieldMapping, setFieldMapping] = useState({
    name: null,
    url: null,
    domain: null,
    headquarters: null,
    employees: null
  });
  const [showFieldMapping, setShowFieldMapping] = useState(false);

  const autoDetectFieldMapping = useCallback((columns) => {
    const detectedMapping = {
      name: null,
      url: null,
      domain: null,
      headquarters: null,
      employees: null
    };

    columns.forEach(col => {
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

    return detectedMapping;
  }, []);

  const handleFileUpload = useCallback(async (uploadedFile) => {
    if (!uploadedFile) return;

    setFile(uploadedFile);
    setLoading(true);

    try {
      const response = await api.uploadFile(uploadedFile);

      setAccounts(response.accounts);
      setColumns(response.columns);

      const detectedMapping = autoDetectFieldMapping(response.columns);
      setFieldMapping(detectedMapping);
      setShowFieldMapping(true);

      toast.success(`Loaded ${response.count} accounts successfully! Please verify field mapping.`);
    } catch (error) {
      toast.error('Error uploading file: ' + error.message);
    } finally {
      setLoading(false);
    }
  }, [autoDetectFieldMapping]);

  const addManualAccount = useCallback((name, url) => {
    if (!name && !url) {
      toast.error('Please enter either company name or domain/URL');
      return false;
    }

    setAccounts(prev => [...prev, { name: name || null, url: url || null }]);
    toast.success('Account added!');
    return true;
  }, []);

  const clearAccounts = useCallback(() => {
    setAccounts([]);
    setFile(null);
    setColumns([]);
    setShowFieldMapping(false);
    setFieldMapping({
      name: null,
      url: null,
      domain: null,
      headquarters: null,
      employees: null
    });
  }, []);

  return {
    file,
    accounts,
    columns,
    loading,
    fieldMapping,
    showFieldMapping,
    setFieldMapping,
    setShowFieldMapping,
    handleFileUpload,
    addManualAccount,
    clearAccounts
  };
};

export default useFileUpload;
