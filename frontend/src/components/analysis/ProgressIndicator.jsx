/**
 * Progress Indicator Component
 * Shows real-time analysis progress
 */
import React from 'react';

const ProgressIndicator = ({ progress }) => {
  if (!progress) return null;

  return (
    <div className="p-6 bg-gradient-to-br from-indigo-50 to-purple-50 border-2 border-indigo-300 rounded-xl shadow-lg animate-pulse">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-indigo-600"></div>
          <span className="text-base font-bold text-indigo-900">
            {progress.message}
          </span>
        </div>
        <span className="text-xl font-extrabold text-indigo-600">
          {progress.percentage}%
        </span>
      </div>
      <div className="w-full bg-indigo-200 rounded-full h-4 overflow-hidden shadow-inner">
        <div
          className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 h-4 rounded-full transition-all duration-500 animate-gradient"
          style={{ width: `${progress.percentage}%` }}
        />
      </div>
      <div className="flex items-center justify-between mt-3">
        <p className="text-sm font-semibold text-gray-700">
          {progress.processed} of {progress.total} accounts analyzed
        </p>
        <p className="text-xs text-gray-500">
          {progress.total - progress.processed} remaining
        </p>
      </div>
    </div>
  );
};

export default ProgressIndicator;
