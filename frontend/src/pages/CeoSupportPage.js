import React, { useState, useEffect, useCallback } from 'react';
import axios from '../services/managedAxios';
import { Loader2, MessageSquare, Send, ChevronDown, ChevronUp,
  AlertCircle, CheckCircle, Clock, X, Plus, Filter, RefreshCw } from 'lucide-react';
import { C } from '../components/CeoLayout';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const STATUS_COLORS = {
  open:        { bg: 'rgba(255,59,48,0.12)', color: '#ff3b30', label: 'Open' },
  in_progress: { bg: 'rgba(255,159,10,0.12)', color: '#ff9f0a', label: 'In Progress' },
  resolved:    { bg: 'rgba(48,209,88,0.12)', color: '#30d158', label: 'Resolved' },
  closed:      { bg: 'rgba(255,255,255,0.08)', color: C.textMuted, label: 'Closed' },
};

const PRIORITY_COLORS = {
  low:      { color: C.textMuted },
  medium:   { color: C.textSub },
  high:     { color: '#ff9f0a' },
  critical: { color: '#ff3b30' },
};

/* ── Stats Card ────────────────────────────────────────────────────────── */
const StatCard = ({ label, value, color }) => (
  <div style={{ background: C.bgCard, borderRadius: 10, padding: '14px 16px',
    border: `1px solid ${C.border}`, minWidth: 100 }}>
    <p style={{ fontSize: 9, fontWeight: 700, color: C.label, margin: '0 0 4px',
      textTransform: 'uppercase', letterSpacing: '0.1em' }}>{label}</p>
    <p style={{ fontSize: 22, fontWeight: 900, color: color || C.text, margin: 0 }}>{value}</p>
  </div>
);

/* ── Ticket Card ───────────────────────────────────────────────────────── */
const TicketCard = ({ ticket, isSelected, onClick }) => {
  const st = STATUS_COLORS[ticket.status] || STATUS_COLORS.open;
  const pr = PRIORITY_COLORS[ticket.priority] || PRIORITY_COLORS.medium;
  
  return (
    <div onClick={onClick}
      style={{ padding: '14px 16px', cursor: 'pointer', borderBottom: `1px solid ${C.divider}`,
        background: isSelected ? 'rgba(10,132,255,0.08)' : 'transparent',
        transition: 'background 0.12s' }}
      onMouseEnter={e => !isSelected && (e.currentTarget.style.background = C.bgHover)}
      onMouseLeave={e => !isSelected && (e.currentTarget.style.background = 'transparent')}>
      
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10, marginBottom: 6 }}>
        <p style={{ fontSize: 13, fontWeight: 700, color: C.text, margin: 0, flex: 1,
          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {ticket.subject}
        </p>
        <span style={{ fontSize: 8, fontWeight: 800, padding: '2px 8px', borderRadius: 10,
          background: st.bg, color: st.color, textTransform: 'uppercase', flexShrink: 0 }}>
          {st.label}
        </span>
      </div>
      
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <span style={{ fontSize: 10, color: C.textMuted }}>{ticket.company_name || 'Unknown'}</span>
        <span style={{ fontSize: 8, color: C.textMuted }}>•</span>
        <span style={{ fontSize: 10, color: pr.color, fontWeight: 600 }}>{ticket.priority}</span>
        <span style={{ fontSize: 8, color: C.textMuted }}>•</span>
        <span style={{ fontSize: 9, color: C.textMuted }}>{(ticket.updated_at || '').slice(0, 16).replace('T', ' ')}</span>
      </div>
    </div>
  );
};

/* ── Ticket Detail Panel ───────────────────────────────────────────────── */
const TicketDetail = ({ ticket, onUpdate, onReply }) => {
  const [replyText, setReplyText] = useState('');
  const [sending, setSending] = useState(false);
  const [noteText, setNoteText] = useState('');
  const [showActions, setShowActions] = useState(false);
  
  if (!ticket) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center',
        height: '100%', color: C.textMuted, fontSize: 13 }}>
        Select a ticket to view details
      </div>
    );
  }
  
  const st = STATUS_COLORS[ticket.status] || STATUS_COLORS.open;
  
  const handleReply = async () => {
    if (!replyText.trim()) return;
    setSending(true);
    try {
      await onReply(ticket.id, replyText);
      setReplyText('');
    } finally { setSending(false); }
  };
  
  const handleStatusChange = async (newStatus) => {
    await onUpdate(ticket.id, { status: newStatus });
    setShowActions(false);
  };
  
  const handlePriorityChange = async (newPriority) => {
    await onUpdate(ticket.id, { priority: newPriority });
    setShowActions(false);
  };
  
  const handleAddNote = async () => {
    if (!noteText.trim()) return;
    await onUpdate(ticket.id, { internal_note: noteText });
    setNoteText('');
  };
  
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div style={{ padding: '16px 20px', borderBottom: `1px solid ${C.divider}`, flexShrink: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
          <div style={{ flex: 1 }}>
            <p style={{ fontSize: 16, fontWeight: 800, color: C.text, margin: '0 0 6px' }}>{ticket.subject}</p>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 11, color: C.textSub }}>{ticket.company_name}</span>
              <span style={{ fontSize: 10, color: C.textMuted }}>by {ticket.created_by}</span>
              <span style={{ fontSize: 9, padding: '2px 8px', borderRadius: 10,
                background: st.bg, color: st.color, fontWeight: 700 }}>{st.label}</span>
            </div>
          </div>
          <button onClick={() => setShowActions(!showActions)}
            style={{ padding: '6px 12px', borderRadius: 6, border: `1px solid ${C.border}`,
              background: 'transparent', fontSize: 11, fontWeight: 600, color: C.textSub, cursor: 'pointer' }}>
            Actions {showActions ? <ChevronUp style={{ width: 10, height: 10, marginLeft: 4 }}/> : <ChevronDown style={{ width: 10, height: 10, marginLeft: 4 }}/>}
          </button>
        </div>
        
        {/* Actions dropdown */}
        {showActions && (
          <div style={{ marginTop: 12, padding: '12px', background: 'rgba(255,255,255,0.03)',
            borderRadius: 8, border: `1px solid ${C.border}` }}>
            <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
              <div>
                <p style={{ fontSize: 9, fontWeight: 700, color: C.label, margin: '0 0 6px', textTransform: 'uppercase' }}>Status</p>
                <div style={{ display: 'flex', gap: 4 }}>
                  {['open', 'in_progress', 'resolved', 'closed'].map(s => (
                    <button key={s} onClick={() => handleStatusChange(s)}
                      style={{ padding: '4px 10px', borderRadius: 4, border: 'none', cursor: 'pointer',
                        fontSize: 10, fontWeight: 600,
                        background: ticket.status === s ? STATUS_COLORS[s].bg : 'rgba(255,255,255,0.05)',
                        color: ticket.status === s ? STATUS_COLORS[s].color : C.textMuted }}>
                      {STATUS_COLORS[s].label}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <p style={{ fontSize: 9, fontWeight: 700, color: C.label, margin: '0 0 6px', textTransform: 'uppercase' }}>Priority</p>
                <div style={{ display: 'flex', gap: 4 }}>
                  {['low', 'medium', 'high', 'critical'].map(p => (
                    <button key={p} onClick={() => handlePriorityChange(p)}
                      style={{ padding: '4px 10px', borderRadius: 4, border: 'none', cursor: 'pointer',
                        fontSize: 10, fontWeight: 600, textTransform: 'capitalize',
                        background: ticket.priority === p ? `${PRIORITY_COLORS[p].color}18` : 'rgba(255,255,255,0.05)',
                        color: ticket.priority === p ? PRIORITY_COLORS[p].color : C.textMuted }}>
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
      
      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '16px 20px' }}>
        {ticket.messages?.map((msg, i) => (
          <div key={msg.id || i} style={{ marginBottom: 16,
            display: 'flex', flexDirection: 'column',
            alignItems: msg.sender === 'ceo' ? 'flex-end' : 'flex-start' }}>
            <div style={{ maxWidth: '80%', padding: '10px 14px', borderRadius: 10,
              background: msg.sender === 'ceo' ? 'rgba(10,132,255,0.15)' : C.bgCard,
              border: `1px solid ${msg.sender === 'ceo' ? 'rgba(10,132,255,0.3)' : C.border}` }}>
              <p style={{ fontSize: 12, color: C.text, margin: 0, whiteSpace: 'pre-wrap' }}>{msg.message}</p>
            </div>
            <p style={{ fontSize: 9, color: C.textMuted, margin: '4px 6px 0' }}>
              {msg.sender_name} • {(msg.timestamp || '').slice(11, 16)}
            </p>
          </div>
        ))}
        
        {/* Internal Notes (CEO only) */}
        {ticket.internal_notes?.length > 0 && (
          <div style={{ marginTop: 20, padding: '12px', background: 'rgba(255,214,10,0.05)',
            borderRadius: 8, border: '1px solid rgba(255,214,10,0.2)' }}>
            <p style={{ fontSize: 9, fontWeight: 700, color: '#ffd60a', margin: '0 0 8px', textTransform: 'uppercase' }}>
              Internal Notes (CEO Only)
            </p>
            {ticket.internal_notes.map((n, i) => (
              <div key={i} style={{ marginBottom: 8, paddingBottom: 8, borderBottom: i < ticket.internal_notes.length - 1 ? `1px solid rgba(255,214,10,0.1)` : 'none' }}>
                <p style={{ fontSize: 11, color: C.textSub, margin: 0 }}>{n.note}</p>
                <p style={{ fontSize: 9, color: C.textMuted, margin: '2px 0 0' }}>{n.by} • {(n.timestamp || '').slice(0, 16)}</p>
              </div>
            ))}
          </div>
        )}
      </div>
      
      {/* Reply + Note input */}
      <div style={{ padding: '12px 20px', borderTop: `1px solid ${C.divider}`, flexShrink: 0 }}>
        {/* Internal note */}
        <div style={{ display: 'flex', gap: 8, marginBottom: 10 }}>
          <input value={noteText} onChange={e => setNoteText(e.target.value)}
            placeholder="Add internal note (CEO only)..."
            style={{ flex: 1, height: 32, padding: '0 12px', fontSize: 11,
              background: 'rgba(255,214,10,0.05)', border: '1px solid rgba(255,214,10,0.2)',
              borderRadius: 6, color: C.text, outline: 'none' }}/>
          <button onClick={handleAddNote} disabled={!noteText.trim()}
            style={{ padding: '0 12px', borderRadius: 6, border: 'none',
              background: noteText.trim() ? 'rgba(255,214,10,0.2)' : 'rgba(255,255,255,0.05)',
              fontSize: 10, fontWeight: 600, color: noteText.trim() ? '#ffd60a' : C.textMuted, cursor: 'pointer' }}>
            <Plus style={{ width: 12, height: 12 }}/>
          </button>
        </div>
        
        {/* Reply to company */}
        <div style={{ display: 'flex', gap: 8 }}>
          <input value={replyText} onChange={e => setReplyText(e.target.value)}
            placeholder="Reply to company..."
            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleReply()}
            style={{ flex: 1, height: 40, padding: '0 14px', fontSize: 12,
              background: C.bgCard, border: `1px solid ${C.border}`,
              borderRadius: 8, color: C.text, outline: 'none' }}/>
          <button onClick={handleReply} disabled={!replyText.trim() || sending}
            style={{ width: 40, height: 40, borderRadius: 8, border: 'none',
              background: replyText.trim() ? C.blue : 'rgba(255,255,255,0.08)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}>
            {sending ? <Loader2 style={{ width: 16, height: 16, color: '#fff', animation: 'spin 1s linear infinite' }}/> :
              <Send style={{ width: 16, height: 16, color: replyText.trim() ? '#fff' : C.textMuted }}/>}
          </button>
        </div>
      </div>
    </div>
  );
};

/* ── Main Page ─────────────────────────────────────────────────────────── */
const CeoSupportPage = () => {
  const [tickets, setTickets] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState(null);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  
  const loadTickets = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      const [t, s] = await Promise.all([
        api.get('/api/ceo/support/tickets', { params }),
        api.get('/api/ceo/support/stats'),
      ]);
      setTickets(t.data.tickets || []);
      setStats(s.data || {});
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, [statusFilter]);
  
  useEffect(() => { loadTickets(); }, [loadTickets]);
  
  const loadTicketDetail = async (id) => {
    setSelectedId(id);
    try {
      const r = await api.get(`/api/ceo/support/tickets/${id}`);
      setSelectedTicket(r.data);
    } catch (e) { console.error(e); }
  };
  
  const handleUpdate = async (id, updates) => {
    try {
      await api.patch(`/api/ceo/support/tickets/${id}`, updates);
      await loadTicketDetail(id);
      loadTickets();
    } catch (e) { console.error(e); }
  };
  
  const handleReply = async (id, message) => {
    try {
      await api.post(`/api/ceo/support/tickets/${id}/reply`, { message });
      await loadTicketDetail(id);
      loadTickets();
    } catch (e) { console.error(e); }
  };
  
  const st = stats.by_status || {};
  
  return (
    <div data-testid="ceo-support-page" style={{ fontFamily: "'Manrope','Inter',sans-serif", height: 'calc(100vh - 80px)', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <div style={{ marginBottom: 16, flexShrink: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
          <div>
            <h1 style={{ fontSize: 24, fontWeight: 900, color: C.text, margin: 0 }}>Support Inbox</h1>
            <p style={{ fontSize: 11, color: C.textMuted, margin: '2px 0 0' }}>Manage customer support tickets</p>
          </div>
          <button onClick={loadTickets} disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '8px 14px',
              borderRadius: 8, border: `1px solid ${C.border}`, background: 'transparent',
              fontSize: 11, fontWeight: 600, color: C.textSub, cursor: 'pointer' }}>
            <RefreshCw style={{ width: 12, height: 12, animation: loading ? 'spin 1s linear infinite' : undefined }}/>
            Refresh
          </button>
        </div>
        
        {/* Stats */}
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <StatCard label="Total" value={stats.total_tickets || 0}/>
          <StatCard label="Open" value={st.open || 0} color="#ff3b30"/>
          <StatCard label="In Progress" value={st.in_progress || 0} color="#ff9f0a"/>
          <StatCard label="Resolved" value={st.resolved || 0} color="#30d158"/>
          <StatCard label="Critical" value={stats.critical_open || 0} color="#ff3b30"/>
        </div>
      </div>
      
      {/* Main content */}
      <div style={{ flex: 1, display: 'flex', gap: 0, minHeight: 0, background: C.bgCard,
        borderRadius: 12, border: `1px solid ${C.border}`, overflow: 'hidden' }}>
        
        {/* Ticket list */}
        <div style={{ width: 360, borderRight: `1px solid ${C.divider}`, display: 'flex', flexDirection: 'column' }}>
          {/* Filter */}
          <div style={{ padding: '12px 16px', borderBottom: `1px solid ${C.divider}`, flexShrink: 0 }}>
            <div style={{ display: 'flex', gap: 4 }}>
              {['', 'open', 'in_progress', 'resolved'].map(s => (
                <button key={s} onClick={() => setStatusFilter(s)}
                  style={{ padding: '5px 10px', borderRadius: 6, border: 'none', cursor: 'pointer',
                    fontSize: 10, fontWeight: 600,
                    background: statusFilter === s ? 'rgba(255,255,255,0.1)' : 'transparent',
                    color: statusFilter === s ? C.text : C.textMuted }}>
                  {s === '' ? 'All' : STATUS_COLORS[s]?.label || s}
                </button>
              ))}
            </div>
          </div>
          
          {/* List */}
          <div style={{ flex: 1, overflowY: 'auto' }}>
            {loading ? (
              <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
                <Loader2 style={{ width: 20, height: 20, color: C.blue, animation: 'spin 1s linear infinite' }}/>
              </div>
            ) : tickets.length === 0 ? (
              <div style={{ padding: 40, textAlign: 'center' }}>
                <MessageSquare style={{ width: 32, height: 32, color: C.textMuted, margin: '0 auto 10px' }}/>
                <p style={{ fontSize: 12, color: C.textMuted }}>No tickets found</p>
              </div>
            ) : tickets.map(t => (
              <TicketCard key={t.id} ticket={t}
                isSelected={selectedId === t.id}
                onClick={() => loadTicketDetail(t.id)}/>
            ))}
          </div>
        </div>
        
        {/* Ticket detail */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <TicketDetail ticket={selectedTicket}
            onUpdate={handleUpdate}
            onReply={handleReply}/>
        </div>
      </div>
      
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoSupportPage;
