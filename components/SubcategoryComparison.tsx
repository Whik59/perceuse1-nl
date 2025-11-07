'use client';

import React from 'react';
import { Lightbulb } from 'lucide-react';

interface SubcategoryComparisonProps {
  title: string;
  commonFeatures?: string;
  comparison: string;
}

const SubcategoryComparison: React.FC<SubcategoryComparisonProps> = ({
  title,
  commonFeatures,
  comparison
}) => {
  if (!comparison) {
    return null;
  }

  return (
    <div className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-4">
        <h2 className="text-2xl font-bold text-white text-center">
          {title}
        </h2>
      </div>

      {/* Content */}
      <div className="p-6">
        {/* Common Features */}
        {commonFeatures && (
          <div className="mb-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
            <div className="flex items-start gap-3">
              <Lightbulb className="w-6 h-6 text-blue-600 flex-shrink-0 mt-1" />
              <p className="text-gray-700 leading-relaxed">
                {commonFeatures}
              </p>
            </div>
          </div>
        )}

        {/* Comparison Text */}
        <div className="prose prose-lg max-w-none">
          <p className="text-gray-700 leading-relaxed whitespace-pre-line">
            {comparison}
          </p>
        </div>
      </div>
    </div>
  );
};

export default SubcategoryComparison;

