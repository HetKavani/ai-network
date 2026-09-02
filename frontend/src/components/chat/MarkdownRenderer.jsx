import React, { useState } from 'react';
import { Copy, Check } from 'lucide-react';

/**
 * ChatGPT-Style High-Fidelity Markdown Renderer
 * Parses headers, bold, italics, blockquotes, lists, inline code, code blocks, tables, and dividers.
 */
export default function MarkdownRenderer({ content = '' }) {
  if (!content || typeof content !== 'string') return null;

  // Split content by code blocks first
  const parts = [];
  const codeBlockRegex = /```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```/g;
  let lastIndex = 0;
  let match;

  while ((match = codeBlockRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      parts.push({
        type: 'text',
        content: content.slice(lastIndex, match.index)
      });
    }
    parts.push({
      type: 'code',
      language: match[1] || 'plaintext',
      code: match[2].trimEnd()
    });
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < content.length) {
    parts.push({
      type: 'text',
      content: content.slice(lastIndex)
    });
  }

  return (
    <div className="markdown-content">
      {parts.map((part, idx) => {
        if (part.type === 'code') {
          return (
            <CodeSnippetBlock 
              key={idx} 
              language={part.language} 
              code={part.code} 
            />
          );
        }
        return <TextMarkdownBlock key={idx} text={part.content} />;
      })}
    </div>
  );
}

function CodeSnippetBlock({ language, code }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="md-code-block-wrapper">
      <div className="md-code-header">
        <span className="md-code-lang">{language.toUpperCase()}</span>
        <button 
          className={`md-code-copy-btn ${copied ? 'copied' : ''}`}
          onClick={handleCopy}
          title="Copy code"
        >
          {copied ? <Check size={13} className="text-success" /> : <Copy size={13} />}
          <span>{copied ? 'Copied!' : 'Copy code'}</span>
        </button>
      </div>
      <pre className="md-code-pre">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function TextMarkdownBlock({ text }) {
  const lines = text.split('\n');
  const elements = [];
  let currentList = null; // { type: 'ul'|'ol', items: [] }
  let currentQuote = [];
  let currentTable = null; // { headers: [], rows: [] }

  const flushList = () => {
    if (currentList) {
      if (currentList.type === 'ul') {
        elements.push(
          <ul key={`ul-${elements.length}`} className="md-ul">
            {currentList.items.map((item, i) => (
              <li key={i} className="md-li">{renderInline(item)}</li>
            ))}
          </ul>
        );
      } else {
        elements.push(
          <ol key={`ol-${elements.length}`} className="md-ol">
            {currentList.items.map((item, i) => (
              <li key={i} className="md-li">{renderInline(item)}</li>
            ))}
          </ol>
        );
      }
      currentList = null;
    }
  };

  const flushQuote = () => {
    if (currentQuote.length > 0) {
      elements.push(
        <blockquote key={`quote-${elements.length}`} className="md-blockquote">
          {currentQuote.map((line, i) => (
            <p key={i} className="md-quote-line">{renderInline(line)}</p>
          ))}
        </blockquote>
      );
      currentQuote = [];
    }
  };

  const flushTable = () => {
    if (currentTable) {
      elements.push(
        <div key={`table-${elements.length}`} className="md-table-wrapper">
          <table className="md-table">
            <thead>
              <tr>
                {currentTable.headers.map((h, i) => (
                  <th key={i}>{renderInline(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {currentTable.rows.map((row, rIdx) => (
                <tr key={rIdx}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx}>{renderInline(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      currentTable = null;
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const rawLine = lines[i];
    const trimmed = rawLine.trim();

    // Empty line
    if (!trimmed) {
      flushList();
      flushQuote();
      flushTable();
      continue;
    }

    // Horizontal Rule (---, ***, ___)
    if (/^(\-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      flushList();
      flushQuote();
      flushTable();
      elements.push(<hr key={`hr-${elements.length}`} className="md-hr" />);
      continue;
    }

    // Table Header or Row (| col1 | col2 |)
    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      flushList();
      flushQuote();
      const cells = trimmed.slice(1, -1).split('|').map(c => c.trim());
      // Check if it's separator row (|---|---|)
      if (cells.every(c => /^:?-+:?$/.test(c))) {
        continue;
      }
      if (!currentTable) {
        currentTable = { headers: cells, rows: [] };
      } else {
        currentTable.rows.push(cells);
      }
      continue;
    } else {
      flushTable();
    }

    // Blockquote (> text)
    if (trimmed.startsWith('>')) {
      flushList();
      const quoteText = trimmed.replace(/^>\s?/, '');
      currentQuote.push(quoteText);
      continue;
    } else {
      flushQuote();
    }

    // Headers (#, ##, ###, ####)
    if (/^#{1,6}\s/.test(trimmed)) {
      flushList();
      if (trimmed.startsWith('#### ')) {
        elements.push(<h4 key={`h4-${elements.length}`} className="md-h4">{renderInline(trimmed.slice(5))}</h4>);
      } else if (trimmed.startsWith('### ')) {
        elements.push(<h3 key={`h3-${elements.length}`} className="md-h3">{renderInline(trimmed.slice(4))}</h3>);
      } else if (trimmed.startsWith('## ')) {
        elements.push(<h2 key={`h2-${elements.length}`} className="md-h2">{renderInline(trimmed.slice(3))}</h2>);
      } else if (trimmed.startsWith('# ')) {
        elements.push(<h1 key={`h1-${elements.length}`} className="md-h1">{renderInline(trimmed.slice(2))}</h1>);
      }
      continue;
    }

    // Unordered List (- item or * item)
    const ulMatch = trimmed.match(/^[-*+]\s+(.*)$/);
    if (ulMatch) {
      if (!currentList || currentList.type !== 'ul') {
        flushList();
        currentList = { type: 'ul', items: [] };
      }
      currentList.items.push(ulMatch[1]);
      continue;
    }

    // Ordered List (1. item)
    const olMatch = trimmed.match(/^\d+\.\s+(.*)$/);
    if (olMatch) {
      if (!currentList || currentList.type !== 'ol') {
        flushList();
        currentList = { type: 'ol', items: [] };
      }
      currentList.items.push(olMatch[1]);
      continue;
    }

    // Regular Paragraph line
    flushList();
    elements.push(
      <p key={`p-${elements.length}`} className="md-p">
        {renderInline(rawLine)}
      </p>
    );
  }

  flushList();
  flushQuote();
  flushTable();

  return <>{elements}</>;
}

/**
 * Recursively parses inline markdown:
 * - Bold: **text** or __text__
 * - Italic: *text* or _text_
 * - Bold+Italic: ***text***
 * - Inline code: `code`
 * - Links: [text](url)
 */
function renderInline(text) {
  if (!text || typeof text !== 'string') return text;

  // Tokenize string with regex capturing inline elements
  const tokens = [];
  const regex = /(\*\*\*[\s\S]+?\*\*\*|\*\*[\s\S]+?\*\*|\*[\s\S]+?\*|___[\s\S]+?___|__[\s\S]+?__|`[^`]+`|\[[^\]]+\]\([^\)]+\))/g;
  let lastIdx = 0;
  let match;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      tokens.push(text.substring(lastIdx, match.index));
    }
    tokens.push(match[0]);
    lastIdx = match.index + match[0].length;
  }

  if (lastIdx < text.length) {
    tokens.push(text.substring(lastIdx));
  }

  return tokens.map((token, idx) => {
    // Bold + Italic (***text*** or ___text___)
    if ((token.startsWith('***') && token.endsWith('***')) || (token.startsWith('___') && token.endsWith('___'))) {
      const inner = token.slice(3, -3);
      return <strong key={idx} className="md-bold"><em className="md-italic">{renderInline(inner)}</em></strong>;
    }

    // Bold (**text** or __text__)
    if ((token.startsWith('**') && token.endsWith('**')) || (token.startsWith('__') && token.endsWith('__'))) {
      const inner = token.slice(2, -2);
      return <strong key={idx} className="md-bold">{renderInline(inner)}</strong>;
    }

    // Italic (*text* or _text_)
    if ((token.startsWith('*') && token.endsWith('*')) || (token.startsWith('_') && token.endsWith('_'))) {
      const inner = token.slice(1, -1);
      return <em key={idx} className="md-italic">{renderInline(inner)}</em>;
    }

    // Inline Code (`code`)
    if (token.startsWith('`') && token.endsWith('`')) {
      const inner = token.slice(1, -1);
      return <code key={idx} className="md-inline-code">{inner}</code>;
    }

    // Link ([text](url))
    const linkMatch = token.match(/^\[([^\]]+)\]\(([^\)]+)\)$/);
    if (linkMatch) {
      return (
        <a 
          key={idx} 
          href={linkMatch[2]} 
          target="_blank" 
          rel="noopener noreferrer" 
          className="md-link"
        >
          {linkMatch[1]}
        </a>
      );
    }

    return token;
  });
}
