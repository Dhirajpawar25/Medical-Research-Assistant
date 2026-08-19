import React, { useState } from 'react';
import { Search, Send } from 'lucide-react';

export default function SearchBar({ onSearch, disabled = false }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !disabled) {
      onSearch(input);
      setInput('');
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="flex gap-2 sm:gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400 pointer-events-none" />
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={disabled}
            placeholder="Ask about medical research, treatments, diseases..."
            className="w-full pl-10 pr-4 py-3 sm:py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition disabled:bg-gray-100 disabled:cursor-not-allowed text-base sm:text-sm"
            autoComplete="off"
            autoCapitalize="sentences"
          />
        </div>
        <button
          type="submit"
          disabled={disabled || !input.trim()}
          className="px-4 sm:px-6 py-3 sm:py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition font-medium flex items-center gap-2 disabled:bg-gray-400 disabled:cursor-not-allowed whitespace-nowrap text-sm sm:text-base min-h-[48px]"
        >
          <Send className="w-4 h-4" />
          <span className="hidden sm:inline">Search</span>
        </button>
      </div>
      <p className="text-xs text-gray-500 mt-2 text-center sm:text-left">
        💡 Tip: Ask specific questions about treatments, symptoms, or recent research findings
      </p>
    </form>
  );
}
