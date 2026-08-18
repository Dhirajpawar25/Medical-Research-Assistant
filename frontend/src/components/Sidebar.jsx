/**
 * Sidebar Navigation Component
 */

import React from 'react';
import { Plus, History, Star, Settings, Github } from 'lucide-react';

export default function Sidebar() {
  return (
    <aside className="w-64 bg-gray-900 text-white shadow-lg p-6 flex flex-col">
      {/* Branding */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold mb-1">🏥 ResearchBot</h1>
        <p className="text-gray-400 text-sm">Agentic RAG • Powered by LangGraph</p>
        <p className="text-gray-500 text-xs mt-2">PubMed + hosted cloud LLM</p>
      </div>

      {/* Navigation */}
      <nav className="space-y-3 flex-1">
        <button className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg hover:bg-gray-800 transition font-medium">
          <Plus className="w-5 h-5" />
          New Research
        </button>
        <button className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg hover:bg-gray-800 transition">
          <History className="w-5 h-5" />
          Recent Searches
        </button>
        <button className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg hover:bg-gray-800 transition">
          <Star className="w-5 h-5" />
          Saved Results
        </button>
      </nav>

      {/* Features Section */}
      <div className="mb-8 pt-6 border-t border-gray-800">
        <h3 className="text-xs font-semibold text-gray-400 mb-3 uppercase">Features</h3>
        <ul className="space-y-2 text-xs text-gray-400">
          <li className="flex items-start gap-2">
            <span className="text-green-400 font-bold mt-0.5">✓</span>
            <span>PubMed retrieval with automatic grading</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-green-400 font-bold mt-0.5">✓</span>
            <span>AI synthesis via hosted cloud LLM</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-green-400 font-bold mt-0.5">✓</span>
            <span>LangSmith tracing & observability</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-green-400 font-bold mt-0.5">✓</span>
            <span>Evidence-based source ranking</span>
          </li>
        </ul>
      </div>

      {/* Bottom Section */}
      <div className="space-y-3 border-t border-gray-800 pt-6">
        <button className="w-full flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-gray-800 transition text-gray-400 hover:text-white">
          <Settings className="w-4 h-4" />
          Settings
        </button>
        <a
          href="https://github.com"
          target="_blank"
          rel="noopener noreferrer"
          className="w-full flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-gray-800 transition text-gray-400 hover:text-white"
        >
          <Github className="w-4 h-4" />
          GitHub
        </a>
      </div>

      {/* Version Info */}
      <div className="text-xs text-gray-600 mt-6 pt-4 border-t border-gray-800">
        <p>v1.0.0</p>
        <p className="mt-1">Built for portfolio • Production-ready</p>
      </div>
    </aside>
  );
}
