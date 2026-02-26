import React, { useState, useEffect } from 'react';
import axios from '../services/managedAxios';
import { MessageSquare, Send, X, ChevronUp, Loader2 } from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const STATUS_BADGES = {
  open:        { bg: '#fee2e2', color: '#dc2626', label: 'Open' },
  in_progress: { bg: '#fef3c7', color: '#d97706', label: 'In Progress' },
  resolved:    { bg: '#d1fae5', color: '#059669', label: 'Resolved' },
  closed:      { bg: '#f3f4f6', color: '#6b7280', label: 'Closed' },
};

const SupportWidget = () => {
  const [open, setOpen] = useState(false);
  const [view, setView] = useState('list'); // list | new | detail
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedTicket, setSelectedTicket] = useState(null);
  
  // New ticket form
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [category, setCategory] = useState('general');
  const [submitting, setSubmitting] = useState(false);
  
  // Reply
  const [replyText, setReplyText] = useState('');
  const [sending, setSending] = useState(false);
  
  const loadTickets = async () => {
    setLoading(true);
    try {
      const r = await api.get('/api/support/tickets');
      setTickets(r.data.tickets || []);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };
  
  const loadTicketDetail = async (id) => {
    try {
      const r = await api.get(`/api/support/tickets/${id}`);
      setSelectedTicket(r.data);
      setView('detail');
    } catch (e) { console.error(e); }
  };
  
  const createTicket = async () => {
    if (!subject.trim() || !message.trim()) return;
    setSubmitting(true);
    try {
      await api.post('/api/support/tickets', { subject, message, category });
      setSubject('');
      setMessage('');
      setCategory('general');
      setView('list');
      loadTickets();
    } catch (e) { console.error(e); alert('Failed to create ticket'); }
    finally { setSubmitting(false); }
  };
  
  const sendReply = async () => {
    if (!replyText.trim() || !selectedTicket) return;
    setSending(true);
    try {
      await api.post(`/api/support/tickets/${selectedTicket.id}/reply`, { message: replyText });
      setReplyText('');
      loadTicketDetail(selectedTicket.id);
    } catch (e) { console.error(e); }
    finally { setSending(false); }
  };
  
  useEffect(() => { if (open) loadTickets(); }, [open]);
  
  return (
    <>
      {/* Floating button */}
      <button onClick={() => setOpen(!open)}
        data-testid="support-widget-toggle"
        style={{ position: 'fixed', bottom: 24, right: 24, width: 56, height: 56,
          borderRadius: '50%', border: 'none', background: '#7c3aed',
          color: '#fff', cursor: 'pointer', zIndex: 9999,
          boxShadow: '0 4px 20px rgba(124,58,237,0.4)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          transition: 'transform 0.2s, box-shadow 0.2s' }}
        onMouseEnter={e => { e.currentTarget.style.transform = 'scale(1.08)'; }}
        onMouseLeave={e => { e.currentTarget.style.transform = 'scale(1)'; }}>
        {open ? <X style={{ width: 24, height: 24 }}/> : <MessageSquare style={{ width: 24, height: 24 }}/>}
      </button>
      
      {/* Panel */}
      {open && (
        <div data-testid="support-widget-panel"
          style={{ position: 'fixed', bottom: 90, right: 24, width: 360, height: 480,
            background: '#fff', borderRadius: 16, boxShadow: '0 8px 40px rgba(0,0,0,0.18)',
            zIndex: 9998, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          
          {/* Header */}
          <div style={{ padding: '16px 20px', background: '#7c3aed', color: '#fff', flexShrink: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div>
                <p style={{ fontSize: 15, fontWeight: 700, margin: 0 }}>
                  {view === 'list' ? 'Support' : view === 'new' ? 'New Ticket' : 'Ticket Detail'}
                </p>
                <p style={{ fontSize: 11, opacity: 0.8, margin: '2px 0 0' }}>
                  {view === 'list' ? `${tickets.length} tickets` : view === 'new' ? 'Create a support request' : selectedTicket?.subject?.slice(0,30)}
                </p>
              </div>
              {view !== 'list' && (
                <button onClick={() => { setView('list'); setSelectedTicket(null); }}
                  style={{ padding: '6px 12px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.3)',
                    background: 'transparent', fontSize: 11, fontWeight: 600, color: '#fff', cursor: 'pointer' }}>
                  Back
                </button>
              )}
            </div>
          </div>
          
          {/* Content */}
          <div style={{ flex: 1, overflowY: 'auto', padding: 0 }}>
            
            {/* List View */}
            {view === 'list' && (
              <>
                {loading ? (
                  <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
                    <Loader2 style={{ width: 24, height: 24, color: '#7c3aed', animation: 'spin 1s linear infinite' }}/>
                  </div>
                ) : tickets.length === 0 ? (
                  <div style={{ padding: 40, textAlign: 'center' }}>
                    <MessageSquare style={{ width: 40, height: 40, color: '#d1d5db', margin: '0 auto 12px' }}/>
                    <p style={{ fontSize: 13, color: '#6b7280', margin: 0 }}>No support tickets yet</p>
                  </div>
                ) : tickets.map(t => {
                  const st = STATUS_BADGES[t.status] || STATUS_BADGES.open;
                  return (
                    <div key={t.id} onClick={() => loadTicketDetail(t.id)}
                      style={{ padding: '14px 20px', cursor: 'pointer', borderBottom: '1px solid #f3f4f6',
                        transition: 'background 0.12s' }}
                      onMouseEnter={e => e.currentTarget.style.background = '#f9fafb'}
                      onMouseLeave={e => e.currentTarget.style.background = 'transparent'}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                        <p style={{ fontSize: 13, fontWeight: 600, color: '#111827', margin: 0,
                          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>
                          {t.subject}
                        </p>
                        <span style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 8,
                          background: st.bg, color: st.color, textTransform: 'uppercase', flexShrink: 0, marginLeft: 8 }}>
                          {st.label}
                        </span>
                      </div>
                      <p style={{ fontSize: 10, color: '#9ca3af', margin: 0 }}>
                        {(t.updated_at || '').slice(0, 16).replace('T', ' ')}
                      </p>
                    </div>
                  );
                })}
              </>
            )}
            
            {/* New Ticket View */}
            {view === 'new' && (
              <div style={{ padding: 20 }}>
                <div style={{ marginBottom: 16 }}>
                  <label style={{ fontSize: 11, fontWeight: 600, color: '#374151', display: 'block', marginBottom: 6 }}>Subject</label>
                  <input value={subject} onChange={e => setSubject(e.target.value)}
                    placeholder="Brief description..."
                    style={{ width: '100%', height: 40, padding: '0 12px', fontSize: 13,
                      border: '1px solid #e5e7eb', borderRadius: 8, outline: 'none',
                      boxSizing: 'border-box' }}/>
                </div>
                <div style={{ marginBottom: 16 }}>
                  <label style={{ fontSize: 11, fontWeight: 600, color: '#374151', display: 'block', marginBottom: 6 }}>Category</label>
                  <select value={category} onChange={e => setCategory(e.target.value)}
                    style={{ width: '100%', height: 40, padding: '0 12px', fontSize: 13,
                      border: '1px solid #e5e7eb', borderRadius: 8, outline: 'none', background: '#fff' }}>
                    <option value="general">General</option>
                    <option value="billing">Billing</option>
                    <option value="bug">Bug Report</option>
                    <option value="feature">Feature Request</option>
                    <option value="urgent">Urgent</option>
                  </select>
                </div>
                <div style={{ marginBottom: 16 }}>
                  <label style={{ fontSize: 11, fontWeight: 600, color: '#374151', display: 'block', marginBottom: 6 }}>Message</label>
                  <textarea value={message} onChange={e => setMessage(e.target.value)}
                    placeholder="Describe your issue or request..."
                    rows={5}
                    style={{ width: '100%', padding: 12, fontSize: 13,
                      border: '1px solid #e5e7eb', borderRadius: 8, outline: 'none',
                      resize: 'none', boxSizing: 'border-box' }}/>
                </div>
                <button onClick={createTicket} disabled={!subject.trim() || !message.trim() || submitting}
                  style={{ width: '100%', height: 44, borderRadius: 8, border: 'none',
                    background: subject.trim() && message.trim() ? '#7c3aed' : '#e5e7eb',
                    color: subject.trim() && message.trim() ? '#fff' : '#9ca3af',
                    fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
                  {submitting ? 'Creating...' : 'Create Ticket'}
                </button>
              </div>
            )}
            
            {/* Detail View */}
            {view === 'detail' && selectedTicket && (
              <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
                {/* Messages */}
                <div style={{ flex: 1, overflowY: 'auto', padding: 16 }}>
                  {selectedTicket.messages?.map((msg, i) => (
                    <div key={i} style={{ marginBottom: 12,
                      display: 'flex', flexDirection: 'column',
                      alignItems: msg.sender === 'company' ? 'flex-end' : 'flex-start' }}>
                      <div style={{ maxWidth: '85%', padding: '10px 14px', borderRadius: 12,
                        background: msg.sender === 'company' ? '#7c3aed' : '#f3f4f6',
                        color: msg.sender === 'company' ? '#fff' : '#111827' }}>
                        <p style={{ fontSize: 13, margin: 0, whiteSpace: 'pre-wrap' }}>{msg.message}</p>
                      </div>
                      <p style={{ fontSize: 9, color: '#9ca3af', margin: '4px 6px 0' }}>
                        {msg.sender_name} • {(msg.timestamp || '').slice(11, 16)}
                      </p>
                    </div>
                  ))}
                </div>
                
                {/* Reply input */}
                {selectedTicket.status !== 'closed' && (
                  <div style={{ padding: 12, borderTop: '1px solid #f3f4f6', flexShrink: 0 }}>
                    <div style={{ display: 'flex', gap: 8 }}>
                      <input value={replyText} onChange={e => setReplyText(e.target.value)}
                        placeholder="Type a reply..."
                        onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendReply()}
                        style={{ flex: 1, height: 40, padding: '0 14px', fontSize: 13,
                          border: '1px solid #e5e7eb', borderRadius: 8, outline: 'none' }}/>
                      <button onClick={sendReply} disabled={!replyText.trim() || sending}
                        style={{ width: 40, height: 40, borderRadius: 8, border: 'none',
                          background: replyText.trim() ? '#7c3aed' : '#e5e7eb',
                          display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}>
                        {sending ? <Loader2 style={{ width: 16, height: 16, color: '#fff', animation: 'spin 1s linear infinite' }}/> :
                          <Send style={{ width: 16, height: 16, color: replyText.trim() ? '#fff' : '#9ca3af' }}/>}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
          
          {/* Footer - New ticket button */}
          {view === 'list' && (
            <div style={{ padding: 12, borderTop: '1px solid #f3f4f6', flexShrink: 0 }}>
              <button onClick={() => setView('new')}
                data-testid="create-ticket-btn"
                style={{ width: '100%', height: 44, borderRadius: 8, border: 'none',
                  background: '#7c3aed', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
                <MessageSquare style={{ width: 16, height: 16 }}/> New Support Ticket
              </button>
            </div>
          )}
        </div>
      )}
      
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </>
  );
};

export default SupportWidget;
