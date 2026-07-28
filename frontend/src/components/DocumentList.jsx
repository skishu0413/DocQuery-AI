import React from 'react';
import { FileText, Trash2, Database } from 'lucide-react';

export default function DocumentList({ files, onDeleteFile, isLoading }) {
  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', justifyContent: 'space-between' }}>
        <h3 className="section-title">Workspace Index</h3>
        <span style={{ 
          fontSize: '0.65rem', 
          color: 'var(--text-muted)', 
          fontFamily: 'var(--font-mono)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.25rem'
        }}>
          <Database size={10} />
          {files.length} {files.length === 1 ? 'file' : 'files'}
        </span>
      </div>

      {isLoading ? (
        <div style={{ 
          fontSize: '0.75rem', 
          color: 'var(--text-muted)', 
          fontFamily: 'var(--font-mono)',
          padding: '1rem',
          textAlign: 'center',
          background: 'rgba(255,255,255,0.02)',
          border: '1px dashed var(--border)',
          borderRadius: '6px'
        }}>
          Loading index...
        </div>
      ) : files.length === 0 ? (
        <div style={{ 
          fontSize: '0.75rem', 
          color: 'var(--text-dark)', 
          fontFamily: 'var(--font-mono)',
          padding: '1.25rem',
          textAlign: 'center',
          background: 'rgba(255,255,255,0.01)',
          border: '1px dashed var(--border)',
          borderRadius: '6px',
          lineHeight: '1.4'
        }}>
          Workspace is empty.<br/>Upload text or PDF files.
        </div>
      ) : (
        <div className="doc-list">
          {files.map((file) => (
            <div key={file.filename} className="doc-item">
              <div className="doc-details">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <FileText size={13} style={{ color: 'var(--primary)', flexShrink: 0 }} />
                  <span className="doc-name" title={file.filename}>{file.filename}</span>
                </div>
                <div className="doc-meta">
                  <span>{formatBytes(file.size_bytes)}</span>
                  <span>•</span>
                  <span className="doc-chunks">{file.chunk_count} Chunks</span>
                </div>
              </div>
              <button 
                className="delete-btn" 
                onClick={() => onDeleteFile(file.filename)}
                title={`Delete ${file.filename}`}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
