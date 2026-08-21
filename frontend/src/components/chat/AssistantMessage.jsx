import React, { useState } from 'react';
import AgentBadge from './AgentBadge';
import PaperResultCard from './PaperResultCard';
import CodeBlock from './CodeBlock';
import { ChevronDown, ChevronUp, Terminal } from 'lucide-react';

export default function AssistantMessage({ message }) {
  const [showTechDetails, setShowTechDetails] = useState(false);

  const {
    text = '',
    agentMetadata,
    rawArtifact,
    technicalDetails
  } = message;

  // Extract paper list if present in rawArtifact
  const papers = rawArtifact?.papers || [];
  // Extract corrected code if present in rawArtifact
  const correctedCode = rawArtifact?.corrected_code;
  const codeLanguage = rawArtifact?.language || 'python';

  return (
    <div className="message-row assistant">
      <div className="assistant-container">
        {/* Compact Agent Used Badge */}
        {agentMetadata && <AgentBadge agentMetadata={agentMetadata} />}

        {/* Text Answer */}
        <div style={{ fontSize: 14, lineHeight: 1.6, color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
          {text}
        </div>

        {/* Paper Results Grid if research query */}
        {papers.length > 0 && (
          <div className="paper-card-list">
            {papers.map((paper, idx) => (
              <PaperResultCard key={idx} paper={paper} />
            ))}
          </div>
        )}

        {/* Code Snippet Block if coding query */}
        {correctedCode && (
          <CodeBlock language={codeLanguage} code={correctedCode} />
        )}

        {/* Technical Details Collapsible (Debugging / Inspection) */}
        {technicalDetails && (
          <div style={{ marginTop: 8 }}>
            <button
              onClick={() => setShowTechDetails(!showTechDetails)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                fontSize: 12,
                color: 'var(--text-muted)',
                padding: '4px 8px',
                borderRadius: 'var(--radius-sm)',
                backgroundColor: 'var(--border-subtle)'
              }}
            >
              <Terminal size={12} />
              <span>View Technical Details</span>
              {showTechDetails ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
            </button>

            {showTechDetails && (
              <div
                style={{
                  marginTop: 8,
                  padding: 12,
                  backgroundColor: 'var(--bg-card)',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--border-subtle)',
                  fontFamily: 'var(--font-mono)',
                  fontSize: 11,
                  color: 'var(--text-secondary)',
                  overflowX: 'auto'
                }}
              >
                <div style={{ marginBottom: 4, fontWeight: 600, color: 'var(--text-primary)' }}>A2A Task State & Metadata</div>
                <pre>{JSON.stringify(technicalDetails, null, 2)}</pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
