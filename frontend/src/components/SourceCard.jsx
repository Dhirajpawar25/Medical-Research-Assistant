/**
 * SourceCard Component
 * Individual source card displayed in Evidence Library
 * Responsive: Adapts padding, text sizes, and touch targets for mobile
 */

import React, { useState } from 'react';
import { ChevronDown, ExternalLink, Award } from 'lucide-react';

export default function SourceCard({ source, index }) {
  const [expanded, setExpanded] = useState(false);

  const getGradeColor = (grade) => {
    if (grade && grade.startsWith('A')) return 'bg-green-100 text-green-700 border-green-300';
    if (grade && grade.startsWith('B')) return 'bg-blue-100 text-blue-700 border-blue-300';
    return 'bg-yellow-100 text-yellow-700 border-yellow-300';
  };

  const getGradeIcon = (grade) => {
    if (grade && grade.startsWith('A')) return '⭐';
    if (grade && grade.startsWith('B')) return '✓✓';
    return '✓';
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden hover:shadow-md transition">
      {/* Card Header */}
      <div
        onClick={() => setExpanded(!expanded)}
        className="p-3 sm:p-4 cursor-pointer hover:bg-gray-50 transition min-h-[48px]"
      >
        <div className="flex items-start gap-2 sm:gap-3">
          {/* Index Badge */}
          <div className="flex-shrink-0 w-6 h-6 sm:w-7 sm:h-7 rounded-full bg-gray-200 text-gray-700 flex items-center justify-center text-xs sm:text-sm font-bold">
            {index}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <h4 className="text-xs sm:text-sm font-semibold text-gray-900 line-clamp-2 leading-tight">
              {source.title}
            </h4>
            <p className="text-xs sm:text-sm text-gray-600 mt-1">
              {source.authors && source.authors.length > 0
                ? source.authors.slice(0, 2).join(', ')
                : 'Unknown Authors'}
              {source.authors && source.authors.length > 2 && ' et al.'}
            </p>
          </div>

          {/* Grade Badge */}
          <div className={`flex-shrink-0 px-2 py-1 rounded border text-xs font-bold ${getGradeColor(source.grade)}`}>
            {getGradeIcon(source.grade)}
          </div>

          {/* Expand Arrow */}
          <ChevronDown
            className={`w-4 h-4 sm:w-5 sm:h-5 text-gray-400 flex-shrink-0 transition ${expanded ? 'rotate-180' : ''}`}
          />
        </div>

        {/* Relevance Score */}
        <div className="mt-2 flex items-center gap-1">
          <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-amber-400 to-orange-500"
              style={{ width: `${(source.relevance_score || 0) * 100}%` }}
            ></div>
          </div>
          <span className="text-xs sm:text-sm font-semibold text-gray-700 min-w-[2rem]">
            {((source.relevance_score || 0) * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      {/* Expanded Details */}
      {expanded && (
        <div className="border-t border-gray-200 bg-gray-50 p-3 sm:p-4 space-y-3 text-xs sm:text-sm">
          {/* Journal & Date */}
          <div>
            <p className="text-gray-500 font-medium text-xs sm:text-sm">Journal</p>
            <p className="text-gray-700">{source.journal}</p>
          </div>

          {/* Published Date */}
          {source.published_date && (
            <div>
              <p className="text-gray-500 font-medium text-xs sm:text-sm">Published</p>
              <p className="text-gray-700">{source.published_date}</p>
            </div>
          )}

          {/* MeSH Terms */}
          {source.mesh_terms && source.mesh_terms.length > 0 && (
            <div>
              <p className="text-gray-500 font-medium text-xs sm:text-sm mb-1">MeSH Terms</p>
              <div className="flex flex-wrap gap-1">
                {source.mesh_terms.map((term, idx) => (
                  <span key={idx} className="bg-white text-gray-700 border border-gray-300 px-2 py-0.5 rounded text-xs">
                    {term}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Abstract Preview */}
          {source.abstract && (
            <div>
              <p className="text-gray-500 font-medium text-xs sm:text-sm mb-1">Abstract</p>
              <p className="text-gray-700 line-clamp-3 leading-relaxed">{source.abstract}</p>
            </div>
          )}

          {/* Links */}
          <div className="flex gap-2 sm:gap-3 pt-2 border-t border-gray-200">
            {source.pmid && (
              <a
                href={`https://pubmed.ncbi.nlm.nih.gov/${source.pmid}/`}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 text-blue-600 hover:text-blue-700 font-medium text-xs sm:text-sm min-h-[44px] px-2 py-1"
              >
                <ExternalLink className="w-3 h-3 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">PubMed</span>
                <span className="sm:hidden">PMID</span>
              </a>
            )}
            {source.url && (
              <a
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 text-blue-600 hover:text-blue-700 font-medium text-xs sm:text-sm min-h-[44px] px-2 py-1"
              >
                <ExternalLink className="w-3 h-3 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">Full Text</span>
                <span className="sm:hidden">Full</span>
              </a>
            )}
          </div>

          {/* Grade Explanation */}
          <div className={`p-2 sm:p-3 rounded ${getGradeColor(source.grade)}`}>
            <p className="font-semibold text-xs sm:text-sm">{source.grade || 'Not Graded'}</p>
          </div>
        </div>
      )}
    </div>
  );
}
