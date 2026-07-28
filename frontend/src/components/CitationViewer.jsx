import React from 'react';
import { X, FileText, CheckCircle } from 'lucide-react';

export default function CitationViewer({ citation, isOpen, onClose }) {
  if (!citation) return null;

  return (
    <div className={`citation-drawer ${isOpen ? 'open' : ''}`}>
      <div className="drawer-header">
        <h3 className="drawer-title">
          <FileText size={16} /> Source Citation
        </h3>
        <button className="close-btn" onClick={onClose}>
          <X size={16} />
        </button>
      </div>

      <div className="drawer-content">
        <div className="drawer-meta-card">
          <div className="meta-row">
            <span className="meta-label">Reference ID</span>
            <span className="meta-value highlight">[{citation.id || 'N/A'}]</span>
          </div>
          <div className="meta-row">
            <span className="meta-label">Document</span>
            <span className="meta-value" style={{ textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap', maxWidth: '200px' }} title={citation.source}>
              {citation.source}
            </span>
          </div>
          <div className="meta-row">
            <span className="meta-label">Page Number</span>
            <span className="meta-value">{citation.page || '1'}</span>
          </div>
          <div className="meta-row">
            <span className="meta-label">Chunk Index</span>
            <span className="meta-value">{citation.chunk_index !== undefined ? citation.chunk_index : 'N/A'}</span>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          <span className="drawer-snippet-title">VERIFIED CONTENT SNIPPET</span>
          <div className="drawer-snippet">
            {citation.text}
          </div>
        </div>

        <div style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '0.35rem', 
          marginTop: 'auto',
          padding: '0.65rem',
          backgroundColor: 'rgba(0, 242, 254, 0.02)',
          border: '1px solid rgba(0, 242, 254, 0.1)',
          borderRadius: '4px'
        }}>
          <CheckCircle size={14} style={{ color: 'var(--primary)', flexShrink: 0 }} />
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            VALIDATED VIA SEMANTIC SEARCH
          </span>
        </div>
      </div>
    </div>
  );
}
