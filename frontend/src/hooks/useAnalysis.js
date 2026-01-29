/**
 * Custom hook for managing analysis state and operations
 */
import { useState, useCallback } from 'react';
import { toast } from 'sonner';
import * as api from '../services/api';

export const useAnalysis = () => {
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState(null);
  const [jobId, setJobId] = useState(null);

  const pollProgress = useCallback(async (jobId, onComplete) => {
    const checkProgress = async () => {
      try {
        const progressData = await api.getProgress(jobId);
        setProgress(progressData);

        if (progressData.status === 'completed') {
          setAnalyzing(false);
          setProgress(null);
          setJobId(null);

          toast.success(`${progressData.message}`, {
            duration: 6000,
            style: {
              background: '#10b981',
              color: '#fff',
              fontSize: '16px',
              fontWeight: 'bold'
            }
          });

          if (onComplete) onComplete();
          return true;
        } else if (progressData.status === 'failed') {
          setAnalyzing(false);
          setProgress(null);
          setJobId(null);
          toast.error(`${progressData.message}`, { duration: 5000 });
          return true;
        }

        return false;
      } catch (error) {
        console.error('Error checking progress:', error);
        return false;
      }
    };

    const interval = setInterval(async () => {
      const done = await checkProgress();
      if (done) {
        clearInterval(interval);
      }
    }, 1000);

    await checkProgress();
  }, []);

  const startAnalysis = useCallback(async ({
    accounts,
    methods,
    analysisDepth,
    fieldMapping,
    mode,
    enrichmentFields,
    onComplete
  }) => {
    if (accounts.length === 0) {
      toast.error('Please upload accounts first');
      return null;
    }

    if (methods.length === 0) {
      toast.error('Please select at least one analysis method');
      return null;
    }

    setAnalyzing(true);
    setProgress(null);

    const useBackground = accounts.length > 20;

    try {
      toast.info(`Analyzing ${accounts.length} accounts...`);

      const response = await api.analyzeAccounts({
        accounts,
        methods,
        analysisDepth,
        fieldMapping,
        mode,
        enrichmentFields,
        background: useBackground
      });

      if (response.job_id) {
        setJobId(response.job_id);
        await pollProgress(response.job_id, onComplete);
      } else {
        setAnalyzing(false);
        toast.success(`Analysis Complete! Successfully analyzed ${response.total_processed} accounts.`, {
          duration: 5000
        });
        if (onComplete) onComplete();
        return response.results;
      }

      return response;
    } catch (error) {
      toast.error('Error analyzing accounts: ' + error.message);
      setAnalyzing(false);
      setProgress(null);
      return null;
    }
  }, [pollProgress]);

  return {
    analyzing,
    progress,
    jobId,
    startAnalysis
  };
};

export default useAnalysis;
