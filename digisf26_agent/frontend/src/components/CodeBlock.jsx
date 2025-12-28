/**
 * Code Block Component
 *
 * Displays code snippets with syntax highlighting and copy functionality.
 *
 * Author: DIGISF'26 Proof of Concept
 */

import React, { useState, useCallback } from 'react';
import './CodeBlock.css';

function CodeBlock({ code, language = 'text', title, showLineNumbers = true }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Failed to copy:', error);
    }
  }, [code]);

  const lines = code.split('\n');

  const getLanguageClass = (lang) => {
    const langMap = {
      'python': 'language-python',
      'py': 'language-python',
      'javascript': 'language-javascript',
      'js': 'language-javascript',
      'json': 'language-json',
      'sql': 'language-sql',
      'bash': 'language-bash',
      'shell': 'language-bash'
    };
    return langMap[lang?.toLowerCase()] || 'language-text';
  };

  const highlightSyntax = (line, index) => {
    // Simple syntax highlighting for Python
    const keywords = ['def', 'class', 'import', 'from', 'return', 'if', 'elif', 'else',
                      'for', 'while', 'try', 'except', 'finally', 'with', 'as', 'in',
                      'and', 'or', 'not', 'is', 'None', 'True', 'False', 'lambda',
                      'async', 'await', 'yield', 'pass', 'break', 'continue', 'global',
                      'nonlocal', 'assert', 'raise', 'del', 'print'];

    const builtins = ['print', 'len', 'str', 'int', 'float', 'list', 'dict', 'set',
                      'tuple', 'range', 'open', 'abs', 'max', 'min', 'sum', 'sorted',
                      'reversed', 'enumerate', 'zip', 'map', 'filter', 'reduce'];

    let highlighted = line;

    // Escape HTML
    highlighted = highlighted
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

    // Highlight strings (simple approach)
    highlighted = highlighted
      .replace(/(["'`])(.*?)\1/g, '<span class="token-string">$&</span>');

    // Highlight numbers
    highlighted = highlighted
      .replace(/\b(\d+\.?\d*)\b/g, '<span class="token-number">$1</span>');

    // Highlight comments
    highlighted = highlighted
      .replace(/(#.*)$/g, '<span class="token-comment">$1</span>');

    // Highlight keywords
    keywords.forEach(keyword => {
      const regex = new RegExp(`\\b(${keyword})\\b`, 'g');
      highlighted = highlighted.replace(regex, '<span class="token-keyword">$1</span>');
    });

    // Highlight builtins
    builtins.forEach(builtin => {
      const regex = new RegExp(`\\b(${builtin})\\b`, 'g');
      highlighted = highlighted.replace(regex, '<span class="token-builtin">$1</span>');
    });

    // Highlight function calls
    highlighted = highlighted
      .replace(/(\w+)(?=\()/g, '<span class="token-function">$1</span>');

    return (
      <div className="code-line" key={index}>
        {showLineNumbers && <span className="line-number">{index + 1}</span>}
        <span className="line-content" dangerouslySetInnerHTML={{ __html: highlighted }} />
      </div>
    );
  };

  return (
    <div className="code-block">
      {title && (
        <div className="code-block-header">
          <span className="code-block-title">{title}</span>
          <span className="code-block-language">{language}</span>
        </div>
      )}
      <div className="code-block-content">
        <pre className={`code-content ${getLanguageClass(language)}`}>
          {lines.map((line, index) => highlightSyntax(line, index))}
        </pre>
        <button
          className={`copy-button ${copied ? 'copied' : ''}`}
          onClick={handleCopy}
          title={copied ? 'Copied!' : 'Copy to clipboard'}
        >
          {copied ? (
            <svg viewBox="0 0 24 24" width="16" height="16">
              <path fill="currentColor" d="M9.9997 15.1709L19.1921 5.97852L20.6063 7.39273L9.9997 17.9993L3.63574 11.6354L5.04996 10.2212L9.9997 15.1709Z" />
            </svg>
          ) : (
            <svg viewBox="0 0 24 24" width="16" height="16">
              <path fill="currentColor" d="M7 6V3C7 2.44772 7.44772 2 8 2H20C20.5523 2 21 2.44772 21 3V17C21 17.5523 20.5523 18 20 18H17V21C17 21.5523 16.5523 22 16 22H4C3.44772 22 3 21.5523 3 21V7C3 6.44772 3.44772 6 4 6H7ZM5 8V20H15V8H5ZM9 6H17V16H19V4H9V6Z" />
            </svg>
          )}
        </button>
      </div>
    </div>
  );
}

export default CodeBlock;
