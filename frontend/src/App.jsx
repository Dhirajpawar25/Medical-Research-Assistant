import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import SearchBar from './components/SearchBar';
import ReasoningEngine from './components/ReasoningEngine';
import EvidenceLibrary from './components/EvidenceLibrary';
import { Menu, X, BookOpen, Filter } from 'lucide-react';
import './index.css';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

/**
 * Medical Research Assistant
 * Responsive split-pane layout with collapsible sidebars for mobile
 * Supports conversation history for follow-up questions
 */
function App() {
  const [sessionId, setSessionId] = useState('');
  const [conversationHistory, setConversationHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [leftSidebarOpen, setLeftSidebarOpen] = useState(false);
  const [rightSidebarOpen, setRightSidebarOpen] = useState(false);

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
      
      // Close sidebars on mobile after search
      if (window.innerWidth < 1024) {
        setLeftSidebarOpen(false);
        setRightSidebarOpen(false);
      }
    } catch (err) {
      console.error('Search failed:', err);
      setError(err.message || 'Failed to fetch research. Make sure the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  // Get sources for evidence library badge
  const lastAssistantMessage = conversationHistory.length > 1 
    ? conversationHistory[conversationHistory.length - 1] 
    : null;
  const sourcesCount = (lastAssistantMessage && lastAssistantMessage.role === 'assistant' && lastAssistantMessage.sources) 
    ? lastAssistantMessage.sources.length 
    : 0;

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Mobile: Left Sidebar Overlay */}
      {leftSidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setLeftSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
      
      {/* Left Sidebar: Navigation - Fixed on desktop, overlay on mobile */}
      <aside className={`fixed lg:relative z-50 w-64 bg-gray-900 text-white shadow-lg flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 ${
        leftSidebarOpen ? 'translate-x-0' : '-translate-x-full'
      }`}>
        <Sidebar onClose={() => setLeftSidebarOpen(false)} />
      </aside>

      {/* Mobile: Right Sidebar Overlay */}
      {rightSidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setRightSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden lg:ml-0">
        {/* Top Bar with Mobile Menu Buttons */}
        <header className="bg-white shadow-sm border-b border-gray-200 p-4 lg:p-6 flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-3">
            {/* Mobile: Left Sidebar Toggle */}
            <button
              className="lg:hidden p-2 rounded-lg hover:bg-gray-100 transition"
              onClick={() => setLeftSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu className="w-6 h-6 text-gray-700" />
            </button>
            
            <div>
              <h1 className="text-xl lg:text-2xl font-bold text-gray-900">🏥 Medical Research Assistant</h1>
              <p className="text-gray-600 text-xs lg:text-sm hidden sm:block">Agentic RAG powered by LangGraph + hosted LLM + PubMed</p>
            </div>
          </div>
          
          {/* Mobile: Right Sidebar Toggle */}
          <button
            className="lg:hidden p-2 rounded-lg hover:bg-gray-100 transition relative"
            onClick={() => setRightSidebarOpen(true)}
            aria-label="Open evidence library"
          >
            <BookOpen className="w-6 h-6 text-gray-700" />
            {sourcesCount > 0 && (
              <span className="absolute -top-1 -right-1 bg-amber-500 text-white text-xs w-5 h-5 rounded-full flex items-center justify-center font-bold">
                {sourcesCount > 9 ? '9+' : sourcesCount}
              </span>
            )}
          </button>
        </header>

        {/* Search Bar */}
        <div className="bg-white border-b border-gray-200 p-4 lg:p-6">
          <SearchBar onSearch={handleSearch} disabled={loading} />
          {error && (
            <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              ⚠️ {error}
            </div>
          )}
        </div>

        {/* Main Content Area - Responsive Layout */}
        <div className="flex-1 flex overflow-hidden">
          {/* Desktop: Split Pane Layout */}
          <div className="hidden lg:flex lg:flex-1 lg:overflow-hidden">
            {/* Main Reasoning Engine Area */}
            <div className="flex-1 flex flex-col border-r border-gray-200 overflow-hidden">
              <ReasoningEngine
                conversationHistory={conversationHistory}
                loading={loading}
              />
            </div>

            {/* Right Sidebar: Evidence Library - Desktop */}
            <div className="w-96 bg-gray-50 border-l border-gray-200 overflow-hidden flex flex-col flex-shrink-0">
              <EvidenceLibrary
                conversationHistory={conversationHistory}
                loading={loading}
              />
            </div>
          </div>

          {/* Mobile: Stacked Layout */}
          <div className="lg:hidden flex flex-col flex-1 overflow-hidden">
            {/* Reasoning Engine - Mobile */}
            <div className="flex-1 overflow-hidden">
              <ReasoningEngine
                conversationHistory={conversationHistory}
                loading={loading}
              />
            </div>
            
            {/* Evidence Library - Mobile (Collapsible Bottom Sheet) */}
            {sourcesCount > 0 && (
              <div className="border-t border-gray-200 bg-white">
                <button
                  onClick={() => setRightSidebarOpen(true)}
                  className="w-full p-3 bg-gray-50 border-b border-gray-200 flex items-center justify-between"
                >
                  <span className="flex items-center gap-2 text-sm font-medium text-gray-700">
                    <Filter className="w-4 h-4" />
                    Evidence Library ({sourcesCount} sources)
                  </span>
                  <BookOpen className="w-5 h-5 text-gray-500" />
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Mobile: Right Sidebar Overlay Panel */}
        {rightSidebarOpen && (
          <div className="fixed inset-0 z-50 lg:hidden flex flex-col">
            <div className="flex-1 bg-white overflow-hidden flex flex-col">
              <div className="p-4 bg-gradient-to-r from-amber-50 to-orange-50 border-b border-gray-200 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <BookOpen className="w-5 h-5 text-amber-600" />
                  Evidence Library
                </h2>
                <button
                  onClick={() => setRightSidebarOpen(false)}
                  className="p-1 rounded-lg hover:bg-gray-200 transition"
                  aria-label="Close evidence library"
                >
                  <X className="w-5 h-5 text-gray-600" />
                </button>
              </div>
              <EvidenceLibrary
                conversationHistory={conversationHistory}
                loading={loading}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;

