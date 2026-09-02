import React, { useState } from 'react';
import AgentBadge from './AgentBadge';
import PaperResultCard from './PaperResultCard';
import CodeBlock from './CodeBlock';
import MarkdownRenderer from './MarkdownRenderer';
import { 
  ChevronDown, 
  ChevronUp, 
  Terminal, 
  Copy, 
  Check, 
  RotateCcw,
  Sparkles,
  Layers
} from 'lucide-react';

export default function AssistantMessage({ message, onRegenerate }) {
  const [showTechDetails, setShowTechDetails] = useState(false);
  const [copied, setCopied] = useState(false);

  const {
    text = '',
    agentMetadata,
    rawArtifact,
    technicalDetails,
    timestamp
  } = message;

  // Extract paper list if present in rawArtifact
  const papers = rawArtifact?.papers || [];
  // Extract corrected code if present in rawArtifact
  const correctedCode = rawArtifact?.corrected_code;
  const codeLanguage = rawArtifact?.language || 'python';

  const handleCopy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formattedTime = timestamp ? new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';

  return (
    <div className="message-row assistant">
      <div className="assistant-container">
        {/* Top Header: Badge, Timestamp, Action Toolbar */}
        <div className="assistant-msg-header">
          {agentMetadata && <AgentBadge agentMetadata={agentMetadata} />}

          <div className="assistant-actions-toolbar">
            {formattedTime && <span className="msg-timestamp">{formattedTime}</span>}

            <button
              className={`msg-action-btn ${copied ? 'success' : ''}`}
              onClick={handleCopy}
              title={copied ? "Copied!" : "Copy response"}
            >
              {copied ? <Check size={13} className="text-success" /> : <Copy size={13} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>

            {onRegenerate && (
              <button
                className="msg-action-btn"
                onClick={onRegenerate}
                title="Regenerate this response"
              >
                <RotateCcw size={13} />
                <span>Retry</span>
              </button>
            )}
          </div>
        </div>

        {/* ChatGPT-Style Rich Markdown Body */}
        <div className="assistant-text-content">
          <MarkdownRenderer content={text} />
        </div>

        {/* Paper Results Grid if research query */}
        {papers.length > 0 && (
          <div className="paper-card-list">
            <div className="section-divider-title">
              <span>Academic Papers Retrieved ({papers.length})</span>
            </div>
            {papers.map((paper, idx) => (
              <PaperResultCard key={idx} paper={paper} />
            ))}
          </div>
        )}

        {/* Code Snippet Block if coding query */}
        {correctedCode && (
          <div className="code-result-section">
            <div className="section-divider-title">
              <span>Generated Implementation (`{codeLanguage}`)</span>
            </div>
            <CodeBlock language={codeLanguage} code={correctedCode} />
          </div>
        )}

        {/* Technical Details Collapsible (A2A Inspection) */}
        {technicalDetails && (
          <div className="tech-details-wrapper">
            <button
              onClick={() => setShowTechDetails(!showTechDetails)}
              className="btn-tech-toggle"
            >
              <Terminal size={12} />
              <span>A2A Protocol & Task Inspection</span>
              {showTechDetails ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
            </button>

            {showTechDetails && (
              <div className="tech-details-box">
                <div className="tech-details-header">
                  <Layers size={13} />
                  <span>A2A Task State & Transitions</span>
                </div>
                <pre>{JSON.stringify(technicalDetails, null, 2)}</pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
