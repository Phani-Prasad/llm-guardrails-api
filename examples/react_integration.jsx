/**
 * React Integration Example for LLM Guardrails API
 */

import React, { useState } from 'react';
import axios from 'axios';

// Configuration
const GUARDRAILS_API_URL = 'http://localhost:8000';
const API_KEY = 'dev-key-12345';

// Custom Hook for Guardrails API
function useGuardrails() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const sendMessage = async (message, options = {}) => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post(
        `${GUARDRAILS_API_URL}/api/llm/chat`,
        {
          provider: options.provider || 'openai',
          model: options.model || 'gpt-4o-mini',
          messages: [{ role: 'user', content: message }],
          policy_id: options.policyId || 'default',
          temperature: options.temperature || 0.7,
          max_tokens: options.maxTokens || 1000
        },
        {
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': API_KEY
          }
        }
      );

      setLoading(false);
      return response.data;
    } catch (err) {
      setLoading(false);
      setError(err.response?.data?.detail || err.message);
      throw err;
    }
  };

  return { sendMessage, loading, error };
}

// Example Chat Component
function ChatWithGuardrails() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [policyId, setPolicyId] = useState('default');
  const { sendMessage, loading, error } = useGuardrails();

  const handleSend = async () => {
    if (!input.trim()) return;

    // Add user message
    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');

    try {
      // Send through guardrails
      const response = await sendMessage(input, { policyId });

      // Add assistant response
      const assistantMessage = {
        role: 'assistant',
        content: response.content,
        guardrails: response.guardrails_applied,
        violations: response.violations
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (err) {
      // Show error message
      setMessages(prev => [...prev, {
        role: 'error',
        content: `Error: ${error || 'Failed to send message'}`
      }]);
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>🛡️ Chat with Guardrails</h2>
        <select 
          value={policyId} 
          onChange={(e) => setPolicyId(e.target.value)}
          className="policy-selector"
        >
          <option value="default">Default Policy</option>
          <option value="strict">Strict Policy</option>
          <option value="permissive">Permissive Policy</option>
        </select>
      </div>

      <div className="messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            <div className="message-content">{msg.content}</div>
            {msg.guardrails && (
              <div className="guardrails-info">
                <small>
                  🔒 PII Detected: {msg.guardrails.pii_masking.pii_detected} | 
                  Injection Check: {msg.guardrails.prompt_injection.detected ? '⚠️ Detected' : '✓ Clean'}
                </small>
              </div>
            )}
            {msg.violations && msg.violations.length > 0 && (
              <div className="violations">
                ⚠️ Violations: {msg.violations.join(', ')}
              </div>
            )}
          </div>
        ))}
        {loading && <div className="loading">Thinking...</div>}
        {error && <div className="error">{error}</div>}
      </div>

      <div className="input-area">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Type your message..."
          disabled={loading}
        />
        <button onClick={handleSend} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  );
}

// Example with Statistics Dashboard
function GuardrailsDashboard() {
  const [stats, setStats] = useState(null);

  React.useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await axios.get(`${GUARDRAILS_API_URL}/api/audit/stats`);
        setStats(response.data);
      } catch (err) {
        console.error('Failed to fetch stats:', err);
      }
    };

    fetchStats();
    const interval = setInterval(fetchStats, 5000); // Update every 5 seconds
    return () => clearInterval(interval);
  }, []);

  if (!stats) return <div>Loading stats...</div>;

  return (
    <div className="dashboard">
      <h2>📊 Guardrails Dashboard</h2>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>{stats.total_requests}</h3>
          <p>Total Requests</p>
        </div>
        <div className="stat-card">
          <h3>{stats.total_violations}</h3>
          <p>Violations Blocked</p>
        </div>
        <div className="stat-card">
          <h3>{stats.total_pii_detected}</h3>
          <p>PII Detected</p>
        </div>
        <div className="stat-card">
          <h3>{stats.average_latency_ms}ms</h3>
          <p>Avg Latency</p>
        </div>
      </div>
      <div className="provider-breakdown">
        <h3>Provider Usage</h3>
        {Object.entries(stats.provider_breakdown).map(([provider, count]) => (
          <div key={provider}>
            {provider}: {count} requests
          </div>
        ))}
      </div>
    </div>
  );
}

export { ChatWithGuardrails, GuardrailsDashboard, useGuardrails };
