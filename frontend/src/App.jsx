import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import SearchBar from './components/SearchBar';
import ReasoningEngine from './components/ReasoningEngine';
import EvidenceLibrary from './components/EvidenceLibrary';
import './index.css';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

/**
 * Medical Research Assistant
 * Split-pane layout with Reasoning Engine (main) and Evidence Library (sidebar)
 * Supports conversation history for follow-up questions
 */
function App() {
  const [sessionId, setSessionId] = useState('');
  const [conversationHistory, setConversationHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Initialize session on component mount
  useEffect(() => {
    // Generate unique session ID
    const newSessionId = `session-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    setSessionId(newSessionId);
    console.log('📌 New session created:', newSessionId);
  }, []);

  const handleSearch = async (searchQuery) => {
    setLoading(true);
    setError('');

    try {
      // Build request with session context
      const requestBody = {
        query: searchQuery,
        session_id: sessionId,
        conversation_history: conversationHistory,
      };

      // Connect to backend API
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
      }

      const data = await response.json();

      // Update conversation history
      setConversationHistory([
        ...conversationHistory,
        {
          role: 'user',
          content: searchQuery,
          timestamp: new Date().toISOString(),
        },
        {
          role: 'assistant',
          content: data.final_report,
          sources: data.sources,
          reasoning_trace: data.reasoning_trace,
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      console.error('Search failed:', err);
      setError(err.message || 'Failed to fetch research. Make sure the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Left Sidebar: Navigation */}
      <Sidebar />

      {/* Main Content Area - Split Pane */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <div className="bg-white shadow-sm border-b border-gray-200 p-6">
          <h1 className="text-3xl font-bold text-gray-900 mb-1">🏥 Medical Research Assistant</h1>
          <p className="text-gray-600 text-sm">Agentic RAG powered by LangGraph + hosted LLM + PubMed</p>
        </div>

        {/* Search Bar */}
        <div className="bg-white border-b border-gray-200 p-6">
          <SearchBar onSearch={handleSearch} disabled={loading} />
          {error && (
            <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              ⚠️ {error}
            </div>
          )}
        </div>

        {/* Split Pane: Reasoning Engine + Evidence Library */}
        <div className="flex-1 flex overflow-hidden">
          {/* Main Reasoning Engine Area */}
          <div className="flex-1 flex flex-col border-r border-gray-200 overflow-hidden">
            <ReasoningEngine
              conversationHistory={conversationHistory}
              loading={loading}
            />
          </div>

          {/* Right Sidebar: Evidence Library */}
          <div className="w-96 bg-gray-50 border-l border-gray-200 overflow-hidden flex flex-col">
            <EvidenceLibrary
              conversationHistory={conversationHistory}
              loading={loading}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;

