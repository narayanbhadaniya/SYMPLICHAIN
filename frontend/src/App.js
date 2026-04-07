import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API = 'http://localhost:8000/api';

// ── colour helpers ──────────────────────────────────────────
const badge = (status) => {
  const map = {
    pending:    { bg: '#fef9c3', color: '#854d0e' },
    processing: { bg: '#dbeafe', color: '#1e40af' },
    done:       { bg: '#dcfce7', color: '#166534' },
    failed:     { bg: '#fee2e2', color: '#991b1b' },
  };
  const s = map[status] || { bg: '#f3f4f6', color: '#374151' };
  return {
    background:   s.bg,
    color:        s.color,
    padding:      '2px 10px',
    borderRadius: 12,
    fontSize:     12,
    fontWeight:   600,
  };
};

// ── sub-components ──────────────────────────────────────────
function Card({ title, children }) {
  return (
    <div style={{
      background: '#fff', border: '1px solid #e5e7eb',
      borderRadius: 12, padding: 24, marginBottom: 20,
    }}>
      {title && <h2 style={{ margin: '0 0 16px', fontSize: 16, fontWeight: 600 }}>{title}</h2>}
      {children}
    </div>
  );
}

function StatPill({ label, value, color = '#6366f1' }) {
  return (
    <div style={{
      background: '#f9fafb', borderRadius: 10, padding: '12px 20px',
      minWidth: 120, textAlign: 'center',
    }}>
      <div style={{ fontSize: 24, fontWeight: 700, color }}>{value}</div>
      <div style={{ fontSize: 12, color: '#6b7280', marginTop: 4 }}>{label}</div>
    </div>
  );
}

// ── main app ────────────────────────────────────────────────
export default function App() {
  const [customerId, setCustomerId]   = useState('customer_1');
  const [payload, setPayload]         = useState('{"shipment_id": "SHP-001", "status": "delivered"}');
  const [requests, setRequests]       = useState([]);
  const [queueInfo, setQueueInfo]     = useState({});
  const [submitting, setSubmitting]   = useState(false);
  const [error, setError]             = useState('');

  // Poll queue depth every 2 seconds
  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await axios.get(`${API}/queue/`);
        setQueueInfo(res.data);
      } catch (_) {}
    };
    fetch();
    const id = setInterval(fetch, 2000);
    return () => clearInterval(id);
  }, []);

  // Poll status of each tracked request
  useEffect(() => {
    if (!requests.length) return;
    const id = setInterval(async () => {
      const updated = await Promise.all(
        requests.map(async (r) => {
          if (r.status === 'done' || r.status === 'failed') return r;
          try {
            const res = await axios.get(`${API}/status/${r.request_id}/`);
            return { ...r, ...res.data };
          } catch (_) { return r; }
        })
      );
      setRequests(updated);
    }, 1500);
    return () => clearInterval(id);
  }, [requests]);

  const handleSubmit = async () => {
    setError('');
    if (!customerId.trim()) { setError('Customer ID is required'); return; }
    let parsedPayload;
    try { parsedPayload = JSON.parse(payload); }
    catch (_) { setError('Payload must be valid JSON'); return; }

    setSubmitting(true);
    try {
      const res = await axios.post(`${API}/submit/`, {
        customer_id: customerId,
        data: parsedPayload,
      });
      setRequests(prev => [{ ...res.data, customer_id: customerId }, ...prev]);
    } catch (e) {
      setError(e.response?.data?.error || 'Submission failed');
    } finally {
      setSubmitting(false);
    }
  };

  const pending = requests.filter(r => r.status === 'pending' || r.status === 'processing').length;
  const done    = requests.filter(r => r.status === 'done').length;
  const failed  = requests.filter(r => r.status === 'failed').length;

  return (
    <div style={{ maxWidth: 860, margin: '40px auto', padding: '0 20px', fontFamily: 'system-ui, sans-serif' }}>

      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontSize: 24, fontWeight: 700, margin: 0 }}>Symplichain Gateway</h1>
        <p style={{ color: '#6b7280', margin: '6px 0 0' }}>
          Rate-limited API gateway · max 3 requests/sec · fair round-robin queue
        </p>
      </div>

      {/* Stats row */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
        <StatPill label="Total submitted" value={requests.length} color="#6366f1" />
        <StatPill label="In queue / processing" value={pending} color="#d97706" />
        <StatPill label="Completed" value={done} color="#16a34a" />
        <StatPill label="Failed" value={failed} color="#dc2626" />
        <StatPill label="Total pending (Redis)" value={queueInfo.total_pending ?? '—'} color="#0891b2" />
      </div>

      {/* Submit form */}
      <Card title="Submit a new request">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div>
            <label style={{ fontSize: 13, fontWeight: 500, display: 'block', marginBottom: 4 }}>
              Customer ID
            </label>
            <input
              value={customerId}
              onChange={e => setCustomerId(e.target.value)}
              style={{
                width: '100%', padding: '8px 12px', borderRadius: 8,
                border: '1px solid #d1d5db', fontSize: 14, boxSizing: 'border-box',
              }}
              placeholder="e.g. customer_1"
            />
          </div>
          <div>
            <label style={{ fontSize: 13, fontWeight: 500, display: 'block', marginBottom: 4 }}>
              JSON Payload
            </label>
            <textarea
              value={payload}
              onChange={e => setPayload(e.target.value)}
              rows={3}
              style={{
                width: '100%', padding: '8px 12px', borderRadius: 8,
                border: '1px solid #d1d5db', fontSize: 13,
                fontFamily: 'monospace', boxSizing: 'border-box', resize: 'vertical',
              }}
            />
          </div>
          {error && (
            <div style={{ color: '#dc2626', fontSize: 13, background: '#fee2e2', padding: '8px 12px', borderRadius: 8 }}>
              {error}
            </div>
          )}
          <button
            onClick={handleSubmit}
            disabled={submitting}
            style={{
              background: submitting ? '#a5b4fc' : '#6366f1', color: '#fff',
              border: 'none', borderRadius: 8, padding: '10px 24px',
              fontSize: 14, fontWeight: 600, cursor: submitting ? 'not-allowed' : 'pointer',
              alignSelf: 'flex-start',
            }}
          >
            {submitting ? 'Submitting…' : 'Submit Request'}
          </button>
        </div>
      </Card>

      {/* Queue depths */}
      {queueInfo.queue_depths && Object.keys(queueInfo.queue_depths).length > 0 && (
        <Card title="Live queue depths (Redis)">
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            {Object.entries(queueInfo.queue_depths).map(([cid, depth]) => (
              <div key={cid} style={{
                background: '#f3f4f6', borderRadius: 8, padding: '8px 16px', fontSize: 13,
              }}>
                <strong>{cid}</strong>: {depth} pending
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Request list */}
      {requests.length > 0 && (
        <Card title="Request tracker (auto-refreshes)">
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #e5e7eb' }}>
                {['ID', 'Customer', 'Status', 'Retries', 'Result'].map(h => (
                  <th key={h} style={{ textAlign: 'left', padding: '6px 8px', fontWeight: 600, color: '#374151' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {requests.map((r, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #f3f4f6' }}>
                  <td style={{ padding: '8px 8px', color: '#6b7280' }}>#{r.request_id}</td>
                  <td style={{ padding: '8px 8px' }}>{r.customer_id}</td>
                  <td style={{ padding: '8px 8px' }}><span style={badge(r.status)}>{r.status}</span></td>
                  <td style={{ padding: '8px 8px', color: '#6b7280' }}>{r.retries ?? 0}</td>
                  <td style={{ padding: '8px 8px', color: '#6b7280', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {r.result ? JSON.stringify(r.result).slice(0, 60) + '…' : r.error || '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <p style={{ textAlign: 'center', color: '#9ca3af', fontSize: 12 }}>
        Symplichain Hackathon Project · Rate Limiting Gateway Demo
      </p>
    </div>
  );
}
