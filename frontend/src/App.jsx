import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import SearchBar from './components/SearchBar';
import ReasoningEngine from './components/ReasoningEngine';
import EvidenceLibrary from './components/EvidenceLibrary';
import './index.css';

/**
 * Medical Research Assistant
 * Split-pane layout with Reasoning Engine (main) and Evidence Library (sidebar)
 */
function App() {
  const [query, setQuery] = useState('');
  const [report, setReport] = useState('');
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [reasoning_trace, setReasoningTrace] = useState([]);

  const handleSearch = async (searchQuery) => {
    setQuery(searchQuery);
    setLoading(true);
    setError('');
    setReport('');
    setSources([]);

    try {
      // Connect to backend API
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: searchQuery }),
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
      }

      const data = await response.json();
      setReport(data.final_report);
      setSources(data.sources || []);
      setReasoningTrace(data.reasoning_trace || []);
    } catch (error) {
      console.error('Search failed:', error);
      setError(error.message || 'Failed to fetch research. Make sure the backend is running.');
      setReport('');
      setSources([]);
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
          <p className="text-gray-600 text-sm">Agentic RAG powered by LangGraph + Ollama + PubMed</p>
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
              query={query}
              report={report}
              loading={loading}
              reasoning_trace={reasoning_trace}
            />
          </div>

          {/* Right Sidebar: Evidence Library */}
          <div className="w-96 bg-gray-50 border-l border-gray-200 overflow-hidden flex flex-col">
            <EvidenceLibrary sources={sources} loading={loading} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;

