/**
 * ReasoningEngine Component
 * Main pane displaying the AI-generated medical reports in a conversation view
 * Responsive: Adapts padding and layout for mobile
 */

import React from 'react';
import { Zap, BookOpen, AlertCircle } from 'lucide-react';
import MarkdownRenderer from './MarkdownRenderer';

export default function ReasoningEngine({ conversationHistory, loading }) {
  const lastMessage = conversationHistory.length > 0 ? conversationHistory[conversationHistory.length - 1] : null;
  const lastAssistantMessage = conversationHistory.length > 1 ? conversationHistory[conversationHistory.length - 1] : null;

  return (
    <div className="flex flex-col h-full bg-white overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 p-3 sm:p-4 bg-gradient-to-r from-blue-50 to-indigo-50 border-b border-gray-200">
        <Zap className="w-5 h-5 text-blue-600" />
        <h2 className="text-base sm:text-lg font-semibold text-gray-900">Reasoning Engine</h2>
        {loading && <span className="ml-auto text-xs sm:text-sm text-gray-500">🔄 Processing...</span>}
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-auto flex flex-col">
        {conversationHistory.length === 0 && !loading && (
          <div className="flex flex-col items-center justify-center h-full text-center p-6 sm:p-8">
            <BookOpen className="w-10 h-10 sm:w-12 sm:h-12 text-gray-300 mb-3" />
            <h3 className="text-lg sm:text-xl font-semibold text-gray-400 mb-2">No Research Yet</h3>
            <p className="text-gray-500 text-sm sm:text-base">
              Enter a medical query above to generate an AI-powered research report
            </p>
          </div>
        )}

        {/* Conversation Messages */}
        {conversationHistory.length > 0 && (
          <div className="flex-1 flex flex-col gap-4 sm:gap-6 p-4 sm:p-6 lg:p-8 overflow-auto">
            {conversationHistory.map((message, idx) => (
              <div key={idx} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`w-full max-w-2xl ${message.role === 'user' ? 'bg-blue-50 border-l-4 border-blue-400' : 'bg-white'}`}>
                  {message.role === 'user' ? (
                    // User Message
                    <div className="p-3 sm:p-4">
                      <div className="flex items-baseline gap-2 mb-2">
                        <span className="font-semibold text-blue-900 text-sm sm:text-base">📝 Your Question:</span>
                      </div>
                      <p className="text-gray-800 text-sm sm:text-base">{message.content}</p>
                    </div>
                  ) : (
                    // Assistant Message
                    <div className="p-3 sm:p-4 border border-gray-200 rounded-lg">
                      <div className="flex items-baseline gap-2 mb-3 flex-wrap">
                        <span className="font-semibold text-green-900 text-sm sm:text-base">🤖 Research Findings:</span>
                        {message.sources && <span className="text-xs text-gray-500">({message.sources.length} sources cited)</span>}
                      </div>
                      <div className="prose prose-sm sm:prose-base max-w-none">
                        <MarkdownRenderer content={message.content} />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Loading State */}
        {loading && conversationHistory.length > 0 && (
          <div className="flex flex-col items-center justify-center p-6 sm:p-8">
            <div className="mb-4">
              <div className="animate-spin rounded-full h-10 w-10 sm:h-12 sm:w-12 border-3 sm:border-4 border-blue-200 border-t-blue-600"></div>
            </div>
            <p className="text-gray-600 font-medium text-sm sm:text-base">Searching PubMed...</p>
            <p className="text-gray-500 text-xs sm:text-sm mt-2">This may take a few moments</p>
          </div>
        )}
      </div>

      {/* Footer - Session Info */}
      {conversationHistory.length > 0 && (
        <div className="border-t border-gray-200 bg-gray-50 p-3 sm:p-4 text-xs sm:text-sm text-gray-600">
          <p>💬 Conversation active • {conversationHistory.filter(m => m.role === 'user').length} question(s) answered</p>
        </div>
      )}
    </div>
  );
}
