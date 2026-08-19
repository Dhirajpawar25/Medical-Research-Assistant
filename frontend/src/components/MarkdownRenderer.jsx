/**
 * MarkdownRenderer Component
 * Renders markdown content with proper styling
 * Responsive: Adapts text sizes for mobile
 */

import React from 'react';

export default function MarkdownRenderer({ content }) {
  const renderMarkdown = (text) => {
    if (!text) return null;

    return text.split('\n').map((line, lineIdx) => {
      // Headings
      if (line.startsWith('## ')) {
        return (
          <h2 key={lineIdx} className="text-lg sm:text-xl font-bold text-gray-900 mt-5 sm:mt-6 mb-2 sm:mb-3">
            {line.substring(3)}
          </h2>
        );
      }
      if (line.startsWith('### ')) {
        return (
          <h3 key={lineIdx} className="text-base sm:text-lg font-semibold text-gray-800 mt-3 sm:mt-4 mb-2">
            {line.substring(4)}
          </h3>
        );
      }

      // Bullet points
      if (line.startsWith('- ')) {
        return (
          <li key={lineIdx} className="ml-4 sm:ml-6 text-gray-700 mb-2 text-sm sm:text-base">
            {line.substring(2)}
          </li>
        );
      }

      // Numbered lists
      if (/^\d+\. /.test(line)) {
        return (
          <li key={lineIdx} className="ml-4 sm:ml-6 text-gray-700 mb-2 list-decimal text-sm sm:text-base">
            {line.replace(/^\d+\. /, '')}
          </li>
        );
      }

      // Citations [n]
      const citationRegex = /\[(\d+)\]/g;
      const renderCitations = (text) => {
        const parts = [];
        let lastIndex = 0;

        text.replace(citationRegex, (match, num, index) => {
          if (index > lastIndex) {
            parts.push(text.substring(lastIndex, index));
          }
          parts.push(
            <span key={`cite-${num}`} className="inline-block bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded ml-1 text-xs font-semibold">
              [{num}]
            </span>
          );
          lastIndex = index + match.length;
        });

        if (lastIndex < text.length) {
          parts.push(text.substring(lastIndex));
        }

        return parts;
      };

      // Empty lines
      if (line.trim() === '') {
        return <div key={lineIdx} className="mb-3 sm:mb-4" />;
      }

      // Regular paragraph
      return (
        <p key={lineIdx} className="text-gray-700 mb-3 leading-relaxed text-sm sm:text-base">
          {renderCitations(line)}
        </p>
      );
    });
  };

  return (
    <div className="prose prose-sm sm:prose-base max-w-none">
      {renderMarkdown(content)}
    </div>
  );
}
