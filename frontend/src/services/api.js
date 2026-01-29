/**
 * API Service for Region Classifier
 * Handles all backend communication
 */
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api`;

/**
 * Upload a CSV or Excel file for analysis
 */
export const uploadFile = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await axios.post(`${API_BASE}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });

  return response.data;
};

/**
 * Submit accounts for analysis
 */
export const analyzeAccounts = async ({
  accounts,
  methods,
  analysisDepth,
  fieldMapping,
  mode,
  enrichmentFields,
  background = false
}) => {
  const response = await axios.post(
    `${API_BASE}/analyze${background ? '?background=true' : ''}`,
    {
      accounts,
      methods,
      analysis_depth: analysisDepth,
      field_mapping: fieldMapping,
      mode,
      enrichment_fields: mode === 'enrichment' ? enrichmentFields : null
    }
  );

  return response.data;
};

/**
 * Get analysis progress for a job
 */
export const getProgress = async (jobId) => {
  const response = await axios.get(`${API_BASE}/progress/${jobId}`);
  return response.data;
};

/**
 * Get results from database
 */
export const getResults = async (mode = 'classification') => {
  const response = await axios.get(`${API_BASE}/results?mode=${mode}`);
  return response.data;
};

/**
 * Clear results from database
 */
export const clearResults = async (mode = 'classification') => {
  const response = await axios.delete(`${API_BASE}/results?mode=${mode}`);
  return response.data;
};

/**
 * Get cache statistics
 */
export const getCacheStats = async () => {
  const response = await axios.get(`${API_BASE}/cache/stats`);
  return response.data;
};

/**
 * Clear the analysis cache
 */
export const clearCache = async () => {
  const response = await axios.delete(`${API_BASE}/cache`);
  return response.data;
};

/**
 * Health check
 */
export const healthCheck = async () => {
  const response = await axios.get(`${BACKEND_URL}/health`);
  return response.data;
};

export default {
  uploadFile,
  analyzeAccounts,
  getProgress,
  getResults,
  clearResults,
  getCacheStats,
  clearCache,
  healthCheck
};
