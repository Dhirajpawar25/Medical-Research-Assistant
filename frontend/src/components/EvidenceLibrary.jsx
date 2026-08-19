/**
 * EvidenceLibrary Component
 * Right sidebar displaying graded sources from PubMed
 * Responsive: Adapts padding, text sizes, and layout for mobile
 */

import React, { useState } from 'react';
import { FileText, BookMarked, Star, Filter, X } from 'lucide-react';
import SourceCard from './SourceCard';

export default function EvidenceLibrary({ conversationHistory, loading }) {
  const [selectedGrade, setSelectedGrade] = useState('all');

  // Get sources from the last assistant message
  const lastAssistantMessage = conversationHistory.length > 1 
    ? conversationHistory[conversationHistory.length - 1] 
    : null;
  
  const sources = (lastAssistantMessage && lastAssistantMessage.role === 'assistant' && lastAssistantMessage.sources) 
    ? lastAssistantMessage.sources 
    : [];

  // Filter sources by grade
  const filteredSources = selectedGrade === 'all'
    ? sources
    : sources.filter(s => s.grade && s.grade.startsWith(selectedGrade));

  // Grade statistics
  const gradeStats = {
    A: sources.filter(s => s.grade && s.grade.startsWith('A')).length,
    B: sources.filter(s => s.grade && s.grade.startsWith('B')).length,
    C: sources.filter(s => s.grade && s.grade.startsWith('C')).length,
  };

  return (
    <div className="flex flex-col h-full bg-white">
      {/* Header */}
      <div className="flex items-center gap-2 p-3 sm:p-4 bg-gradient-to-r from-amber-50 to-orange-50 border-b border-gray-200">
        <BookMarked className="w-5 h-5 text-amber-600" />
        <h2 className="text-base sm:text-lg font-semibold text-gray-900">Evidence Library</h2>
        {sources.length > 0 && (
          <span className="ml-auto bg-amber-100 text-amber-700 px-2 py-1 rounded-full text-xs font-semibold">
            {sources.length}
          </span>
        )}
      </div>

      {/* Stats */}
      {!loading && sources.length > 0 && (
        <div className="grid grid-cols-3 gap-2 p-2 sm:p-3 bg-gray-50 border-b border-gray-200 text-center text-xs sm:text-sm">
          <div className="p-2 bg-green-50 rounded-lg">
            <div className="font-bold text-green-700 text-lg sm:text-xl">{gradeStats.A}</div>
            <div className="text-green-600 text-xs">Grade A</div>
          </div>
          <div className="p-2 bg-blue-50 rounded-lg">
            <div className="font-bold text-blue-700 text-lg sm:text-xl">{gradeStats.B}</div>
            <div className="text-blue-600 text-xs">Grade B</div>
          </div>
          <div className="p-2 bg-yellow-50 rounded-lg">
            <div className="font-bold text-yellow-700 text-lg sm:text-xl">{gradeStats.C}</div>
            <div className="text-yellow-600 text-xs">Grade C</div>
          </div>
        </div>
      )}

      {/* Filter Buttons */}
      {!loading && sources.length > 0 && (
        <div className="flex gap-1 sm:gap-2 p-2 sm:p-3 bg-white border-b border-gray-200 overflow-x-auto">
          <button
            onClick={() => setSelectedGrade('all')}
            className={`px-2 sm:px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition ${
              selectedGrade === 'all'
                ? 'bg-gray-900 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            All ({sources.length})
          </button>
          <button
            onClick={() => setSelectedGrade('A')}
            className={`px-2 sm:px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition ${
              selectedGrade === 'A'
                ? 'bg-green-600 text-white'
                : 'bg-green-50 text-green-700 hover:bg-green-100'
            }`}
          >
            A ({gradeStats.A})
          </button>
          <button
            onClick={() => setSelectedGrade('B')}
            className={`px-2 sm:px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition ${
              selectedGrade === 'B'
                ? 'bg-blue-600 text-white'
                : 'bg-blue-50 text-blue-700 hover:bg-blue-100'
            }`}
          >
            B ({gradeStats.B})
          </button>
          <button
            onClick={() => setSelectedGrade('C')}
            className={`px-2 sm:px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition ${
              selectedGrade === 'C'
                ? 'bg-yellow-600 text-white'
                : 'bg-yellow-50 text-yellow-700 hover:bg-yellow-100'
            }`}
          >
            C ({gradeStats.C})
          </button>
        </div>
      )}

      {/* Sources List */}
      <div className="flex-1 overflow-y-auto">
        {!loading && sources.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center p-4 sm:p-6">
            <FileText className="w-8 h-8 sm:w-10 sm:h-10 text-gray-300 mb-3" />
            <p className="text-gray-500 text-sm">No sources yet</p>
            <p className="text-gray-400 text-xs mt-1">Run a research query to see sources</p>
          </div>
        )}

        {loading && (
          <div className="flex items-center justify-center h-full">
            <div className="animate-spin rounded-full h-8 w-8 border-2 border-amber-200 border-t-amber-600"></div>
          </div>
        )}

        {!loading && filteredSources.length > 0 && (
          <div className="space-y-2 p-2 sm:p-3">
            {filteredSources.map((source, idx) => (
              <SourceCard key={idx} source={source} index={idx + 1} />
            ))}
          </div>
        )}

        {!loading && sources.length > 0 && filteredSources.length === 0 && (
          <div className="flex items-center justify-center h-full text-center p-4 sm:p-6">
            <div>
              <Filter className="w-8 h-8 sm:w-10 sm:h-10 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500 text-sm">No sources match this grade</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
