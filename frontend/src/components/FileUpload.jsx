import React, { useState, useRef } from 'react';
import { Upload, FileText, CheckCircle, AlertTriangle } from 'lucide-react';

export default function FileUpload({ onUploadSuccess, apiKey, backendUrl }) {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [statusType, setStatusType] = useState(''); // 'success' | 'error' | ''
  const fileInputRef = useRef(null);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      uploadFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      uploadFile(e.target.files[0]);
    }
  };

  const triggerFileInput = () => {
    fileInputRef.current.click();
  };

  const uploadFile = async (file) => {
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    if (ext !== '.pdf' && ext !== '.txt') {
      setStatusType('error');
      setStatusMsg('Unsupported format. Only PDF and TXT documents are allowed.');
      return;
    }

    setIsUploading(true);
    setStatusMsg('');
    setStatusType('');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const headers = {};
      if (apiKey) {
        headers['x-gemini-api-key'] = apiKey;
      }

      const response = await fetch(`${backendUrl}/api/v1/upload`, {
        method: 'POST',
        headers: headers,
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to upload document.');
      }

      setStatusType('success');
      setStatusMsg(`Successfully indexed: ${file.name}`);
      if (onUploadSuccess) {
        onUploadSuccess(file.name);
      }
    } catch (err) {
      console.error(err);
      setStatusType('error');
      setStatusMsg(err.message || 'Error uploading document.');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="upload-container">
      <div 
        className={`upload-card ${isDragging ? 'dragging' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={triggerFileInput}
      >
        <input 
          type="file" 
          ref={fileInputRef}
          onChange={handleFileChange}
          accept=".pdf,.txt"
          style={{ display: 'none' }}
        />
        
        <Upload className="upload-icon" size={32} />
        <p className="upload-card-text">Drag & Drop Document</p>
        <p className="upload-card-subtext">Supports PDF, TXT (Max 20MB)</p>

        {isUploading && (
          <div className="scanning-overlay">
            <div className="scanning-bar"></div>
            <p className="scanning-text">INDEXING VECTOR DATA...</p>
          </div>
        )}
      </div>

      {statusMsg && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
          marginTop: '0.75rem',
          padding: '0.5rem 0.75rem',
          borderRadius: '6px',
          fontSize: '0.75rem',
          backgroundColor: statusType === 'success' ? 'rgba(0, 242, 254, 0.05)' : 'rgba(255, 51, 102, 0.05)',
          border: `1px solid ${statusType === 'success' ? 'rgba(0, 242, 254, 0.2)' : 'rgba(255, 51, 102, 0.2)'}`,
          color: statusType === 'success' ? 'var(--primary)' : 'var(--accent-red)'
        }}>
          {statusType === 'success' ? (
            <CheckCircle size={14} style={{ flexShrink: 0 }} />
          ) : (
            <AlertTriangle size={14} style={{ flexShrink: 0 }} />
          )}
          <span>{statusMsg}</span>
        </div>
      )}
    </div>
  );
}
