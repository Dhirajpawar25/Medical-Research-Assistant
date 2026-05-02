/**
 * ReasoningEngine Component
 * Main pane displaying the AI-generated medical report
 */

import React from 'react';
import { Zap, BookOpen, AlertCircle } from 'lucide-react';
import MarkdownRenderer from './MarkdownRenderer';

export default function ReasoningEngine({ query, report, loading, reasoning_trace }) {
  return (
    <div className="flex flex-col h-full bg-white overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 border-b border-gray-200">
        <Zap className="w-5 h-5 text-blue-600" />
        <h2 className="text-lg font-semibold text-gray-900">Reasoning Engine</h2>
        {loading && <span className="ml-auto text-sm text-gray-500">🔄 Processing...</span>}
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-auto">
        {!query && !report && !loading && (
          <div className="flex flex-col items-center justify-center h-full text-center p-8">
            <BookOpen className="w-12 h-12 text-gray-300 mb-4" />
            <h3 className="text-xl font-semibold text-gray-400 mb-2">No Research Yet</h3>
            <p className="text-gray-500">
              Enter a medical query above to generate an AI-powered research report
            </p>
          </div>
        )}

        {loading && (
          <div className="flex flex-col items-center justify-center h-full p-8">
            <div className="mb-4">
              <div className="animate-spin rounded-full h-16 w-16 border-4 border-blue-200 border-t-blue-600"></div>
            </div>
            <p className="text-gray-600 font-medium">Searching PubMed...</p>
            <p className="text-gray-500 text-sm mt-2">This may take a few moments</p>

            {/* Progress Steps */}
            {reasoning_trace && reasoning_trace.length > 0 && (
              <div className="mt-6 space-y-2 w-full max-w-sm">
                {reasoning_trace.map((step, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm">
                    <div className="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-xs font-bold">
                      ✓
                    </div>
                    <span className="text-gray-600 capitalize">{step.node}</span>
                    {step.articles_found && <span className="text-gray-500">({step.articles_found} articles)</span>}
                    {step.articles_graded && <span className="text-gray-500">({step.articles_graded} graded)</span>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {report && !loading && (
          <div className="p-8 prose prose-sm max-w-none">
            <div className="mb-6">
              <div className="inline-block px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-xs font-semibold">
                Query: {query}
              </div>
            </div>
            <MarkdownRenderer content={report} />
          </div>
        )}
      </div>

      {/* Footer - Workflow Trace */}
      {reasoning_trace && reasoning_trace.length > 0 && (
        <div className="border-t border-gray-200 bg-gray-50 p-4 text-xs">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-gray-500 mt-0.5 flex-shrink-0" />
            <div className="space-y-1">
              <p className="font-semibold text-gray-700">Workflow Trace</p>
              <div className="space-y-1 mt-2">
                {reasoning_trace.map((step, idx) => (
                  <div key={idx} className="text-gray-600 flex items-center gap-2">
                    <span className="text-gray-400">→</span>
                    <span className="capitalize font-medium">{step.node}</span>
                    {step.articles_found && <span className="text-gray-500">({step.articles_found} articles)</span>}
                    {step.articles_graded && <span className="text-gray-500">({step.articles_graded} graded)</span>}
                    {step.status && <span className="text-green-600">({step.status})</span>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
