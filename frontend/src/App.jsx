import React, { useState, useEffect } from 'react';
import { Search, Key, RefreshCw, Database, Terminal, ShieldAlert } from 'lucide-react';
import FileUpload from './components/FileUpload';
import DocumentList from './components/DocumentList';
import ChatInterface from './components/ChatInterface';
import CitationViewer from './components/CitationViewer';

const BACKEND_URL = 'http://localhost:8000';

function App() {
  const [apiKey, setApiKey] = useState(() => {
    return localStorage.getItem('gemini_api_key') || '';
  });
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isFilesLoading, setIsFilesLoading] = useState(false);
  
  // Citation drawer state
  const [selectedCitation, setSelectedCitation] = useState(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  
  // API and Server health states
  const [serverStatus, setServerStatus] = useState('CONNECTING'); // 'CONNECTED' | 'DISCONNECTED' | 'CONNECTING'
  const [hasServerKey, setHasServerKey] = useState(false);

  useEffect(() => {
    localStorage.setItem('gemini_api_key', apiKey);
  }, [apiKey]);

  const checkServerHealth = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/`);
      if (response.ok) {
        const data = await response.json();
        setServerStatus('CONNECTED');
        // If the backend has a server-side key, let the frontend know
        setHasServerKey(data.has_server_key || false);
        fetchFiles();
      } else {
        setServerStatus('DISCONNECTED');
      }
    } catch (err) {
      console.error('Server connection error:', err);
      setServerStatus('DISCONNECTED');
    }
  };

  useEffect(() => {
    checkServerHealth();
    // Poll health every 15 seconds to keep UI state accurate
    const interval = setInterval(checkServerHealth, 15000);
    return () => clearInterval(interval);
  }, [apiKey]);

  const fetchFiles = async () => {
    setIsFilesLoading(true);
    try {
      const headers = {};
      if (apiKey) {
        headers['x-gemini-api-key'] = apiKey;
      }
      const response = await fetch(`${BACKEND_URL}/api/v1/files`, { headers });
      if (response.ok) {
        const data = await response.json();
        setFiles(data);
      }
    } catch (err) {
      console.error('Error fetching file list:', err);
    } finally {
      setIsFilesLoading(false);
    }
  };

  const handleSendMessage = async (text) => {
    const userMsg = { role: 'user', content: text };
    const newMessages = [...messages, userMsg];
    setMessages(newMessages);
    setIsGenerating(true);

    try {
      const headers = {
        'Content-Type': 'application/json',
      };
      if (apiKey) {
        headers['x-gemini-api-key'] = apiKey;
      }

      // Keep context history small (last 10 messages) to be token-efficient
      const chatHistory = messages.map(m => ({ role: m.role, content: m.content }));

      const response = await fetch(`${BACKEND_URL}/api/v1/chat`, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify({
          query: text,
          history: chatHistory
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Generation failed.');
      }

      setMessages([
        ...newMessages,
        {
          role: 'assistant',
          content: data.answer,
          citations: data.citations
        }
      ]);
    } catch (err) {
      console.error(err);
      setMessages([
        ...newMessages,
        {
          role: 'assistant',
          content: `⚠️ Error: ${err.message}\n\nPlease verify that your Gemini API Key is valid and active, and that the backend server is running correctly.`,
          citations: []
        }
      ]);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDeleteFile = async (filename) => {
    if (!window.confirm(`Are you sure you want to remove '${filename}' from the search index?`)) {
      return;
    }

    try {
      const headers = {};
      if (apiKey) {
        headers['x-gemini-api-key'] = apiKey;
      }
      const response = await fetch(`${BACKEND_URL}/api/v1/files/${filename}`, {
        method: 'DELETE',
        headers
      });

      if (response.ok) {
        fetchFiles();
      } else {
        const data = await response.json();
        alert(data.detail || 'Failed to delete file.');
      }
    } catch (err) {
      console.error(err);
      alert('Connection error. Could not delete file.');
    }
  };

  const handleSelectCitation = (citation) => {
    setSelectedCitation(citation);
    setIsDrawerOpen(true);
  };

  const handleResetChat = () => {
    if (messages.length > 0 && window.confirm('Clear conversation history?')) {
      setMessages([]);
      setSelectedCitation(null);
      setIsDrawerOpen(false);
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar Panel */}
      <aside className="sidebar">
        <div className="brand-section">
          <Terminal className="brand-icon" size={24} />
          <span className="brand-title">DocQuery AI</span>
          <span className="brand-version">v1.0</span>
        </div>

        {/* API Credentials */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          <span className="section-title" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
            <Key size={11} /> API Credentials
          </span>
          <div className="api-key-container">
            <Key size={14} style={{ color: 'var(--text-dark)' }} />
            <input
              type="password"
              className="api-key-input"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Enter Gemini API Key..."
            />
          </div>
          <p style={{ fontSize: '0.62rem', color: 'var(--text-muted)', lineHeight: '1.3' }}>
            {!apiKey && !hasServerKey ? (
              <span style={{ color: 'var(--accent-amber)', display: 'flex', alignItems: 'center', gap: '0.15rem' }}>
                <ShieldAlert size={10} /> Enter API Key to search and query documents.
              </span>
            ) : (
              <span>Using configured Gemini API key for document indexing and generation.</span>
            )}
          </p>
        </div>

        {/* File Ingestion Dropzone */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          <span className="section-title">Upload Documents</span>
          <FileUpload 
            onUploadSuccess={() => fetchFiles()} 
            apiKey={apiKey} 
            backendUrl={BACKEND_URL}
          />
        </div>

        {/* Indexed Documents List */}
        <DocumentList 
          files={files} 
          onDeleteFile={handleDeleteFile} 
          isLoading={isFilesLoading} 
        />
        
        {/* Footer status */}
        <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '0.65rem', color: 'var(--text-dark)', fontFamily: 'var(--font-mono)' }}>
            SYS_DB: LOCAL_CHROMA
          </span>
          <button 
            onClick={checkServerHealth}
            style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
            title="Refresh Server Connection"
          >
            <RefreshCw size={12} />
          </button>
        </div>
      </aside>

      {/* Main Panel */}
      <main className="main-content">
        <header className="app-header">
          <div className="header-status">
            <div 
              className="status-indicator" 
              style={{ backgroundColor: serverStatus === 'CONNECTED' ? 'var(--primary)' : 'var(--accent-red)', boxShadow: serverStatus === 'CONNECTED' ? '0 0 8px var(--primary)' : '0 0 8px var(--accent-red)' }}
            />
            <span>API_STATUS: {serverStatus}</span>
          </div>

          <div style={{ display: 'flex', gap: '1rem' }}>
            {messages.length > 0 && (
              <button 
                onClick={handleResetChat}
                style={{
                  background: 'transparent',
                  border: '1px solid var(--border)',
                  color: 'var(--text-muted)',
                  fontSize: '0.75rem',
                  padding: '0.35rem 0.75rem',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  fontFamily: 'var(--font-mono)',
                  transition: 'var(--transition-fast)'
                }}
                onMouseEnter={(e) => {
                  e.target.style.borderColor = 'var(--primary)';
                  e.target.style.color = 'var(--text-main)';
                }}
                onMouseLeave={(e) => {
                  e.target.style.borderColor = 'var(--border)';
                  e.target.style.color = 'var(--text-muted)';
                }}
              >
                RESET_SESSION
              </button>
            )}
          </div>
        </header>

        {/* Chat Stream Area */}
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          <ChatInterface
            messages={messages}
            onSendMessage={handleSendMessage}
            isGenerating={isGenerating}
            onSelectCitation={handleSelectCitation}
          />

          {/* Sliding Citation Panel */}
          <CitationViewer
            citation={selectedCitation}
            isOpen={isDrawerOpen}
            onClose={() => setIsDrawerOpen(false)}
          />
        </div>
      </main>
    </div>
  );
}

export default App;
