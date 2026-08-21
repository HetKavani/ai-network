import React from 'react';
import { ExternalLink, BookOpen } from 'lucide-react';

export default function PaperResultCard({ paper }) {
  if (!paper) return null;

  const {
    title = 'Untitled Paper',
    authors = [],
    year = 'N/A',
    citation_count = null,
    source = 'Semantic Scholar',
    url = '#',
    summary = 'No summary available.'
  } = paper;

  const authorStr = Array.isArray(authors) ? authors.join(', ') : authors || 'Unknown Authors';
  const citationStr = citation_count !== null && citation_count !== undefined
    ? `${citation_count.toLocaleString()} citations`
    : 'arXiv Preprint';

  return (
    <div className="paper-card">
      <div className="paper-card-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <BookOpen size={16} style={{ color: 'var(--badge-paper-text)' }} />
          <span className="paper-card-title">{title}</span>
        </div>
        <span className="paper-card-badge">{source}</span>
      </div>

      <div className="paper-card-meta">
        <span>{authorStr}</span> • <span>{year}</span> • <span style={{ fontWeight: 500 }}>{citationStr}</span>
      </div>

      <div className="paper-card-summary">
        {summary}
      </div>

      {url && url !== '#' && (
        <a href={url} target="_blank" rel="noopener noreferrer" className="paper-card-link">
          <span>Open Paper</span>
          <ExternalLink size={12} />
        </a>
      )}
    </div>
  );
}
