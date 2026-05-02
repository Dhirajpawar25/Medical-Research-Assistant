import React from 'react';

export default function ResearchCard({ result }) {
  return (
    <div className="bg-white rounded-lg shadow-md hover:shadow-lg transition p-6 border border-gray-200">
      <div className="flex items-start justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900 flex-1">
          {result.title || 'Untitled Research'}
        </h3>
        {result.source && (
          <span className="text-xs bg-primary text-white px-2 py-1 rounded whitespace-nowrap ml-2">
            {result.source}
          </span>
        )}
      </div>

      <p className="text-gray-600 text-sm mb-4 line-clamp-3">
        {result.abstract || result.description || 'No description available'}
      </p>

      <div className="flex flex-wrap gap-2 mb-4">
        {result.tags && result.tags.slice(0, 3).map((tag, idx) => (
          <span key={idx} className="text-xs bg-gray-100 text-gray-700 px-2 py-1 rounded">
            {tag}
          </span>
        ))}
      </div>

      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>{result.date || 'Date unavailable'}</span>
        <a
          href={result.url || '#'}
          target="_blank"
          rel="noopener noreferrer"
          className="text-primary hover:underline font-medium"
        >
          View Details →
        </a>
      </div>
    </div>
  );
}
