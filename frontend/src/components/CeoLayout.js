import React, { useState } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { signOutAll } from '../services/signOut';
import { LayoutDashboard, Building2, Bell, LogOut, Shield, Menu, Megaphone, MessageSquare, BarChart3 } from 'lucide-react';

/* ── CEO Design Tokens ────────────────────────────────────────────────────
   Deep black + bright white. Accents: red #ff3b30, blue #0a84ff. No gradients, no amber, no mud. Clean like a Bloomberg terminal.
*/
export const C = {
  bg:       '#000000',
  bgCard:   '#111111',
  bgHover:  '#1a1a1a',
  bgSidebar:'#0a0a0a',
  border:   'rgba(255,255,255,0.08)',
  borderHi: 'rgba(255,255,255,0.16)',
  text:     '#ffffff',
  textSub:  'rgba(255,255,255,0.55)',
  textMuted:'rgba(255,255,255,0.25)',
  label:    'rgba(255,255,255,0.35)',
  red:      '#ff3b30',
  blue:     '#0a84ff',
  green:    '#30d158',
  yellow:   '#ffd60a',
  divider:  'rgba(255,255,255,0.06)',
};

const CEO_NAV = [
  { path:'/ceo',             icon:LayoutDashboard, label:'Command Center', exact:true },
  { path:'/ceo/companies',   icon:Building2,        label:'Companies' },
  { path:'/ceo/support',     icon:MessageSquare,    label:'Support Inbox' },
  { path:'/ceo/broadcasts',  icon:Megaphone,        label:'Broadcasts' },
  { path:'/ceo/alerts',      icon:Bell,             label:'Alerts & Risk' },
  { path:'/ceo/reports',     icon:BarChart3,        label:'Report Migration' },
];

const CeoLayout = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const Sidebar = () => (
    <div style={{ width:220, height:'100%', display:'flex', flexDirection:'column',
      background: C.bgSidebar, borderRight:`1px solid ${C.border}` }}>
      {/* Logo */}
      <div style={{ padding:'22px 18px 16px', borderBottom:`1px solid ${C.divider}` }}>
        <div style={{ display:'flex', alignItems:'center', gap:9 }}>
          <div style={{ width:32,height:32,borderRadius:9,
            background:'#fff', display:'flex',alignItems:'center',justifyContent:'center',
            boxShadow:'0 0 0 1px rgba(255,255,255,0.1)' }}>
            <img src="/sitepe-logo.png" alt="" style={{ width:'100%',height:'100%',borderRadius:7,display:'block' }} />
          </div>
          <div>
            <p style={{ fontSize:14,fontWeight:900,color:C.text,margin:0,letterSpacing:'-0.01em' }}>sitepe</p>
            <div style={{ display:'flex',alignItems:'center',gap:4 }}>
              <Shield style={{ width:8,height:8,color:C.blue }} />
              <p style={{ fontSize:8,color:C.blue,margin:0,fontWeight:800,letterSpacing:'0.12em' }}>CEO ACCESS</p>
            </div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex:1, padding:'12px 10px', display:'flex', flexDirection:'column', gap:2 }}>
        {CEO_NAV.map(({ path, icon:Icon, label, exact }) => (
          <NavLink key={path} to={path} end={exact}
            onClick={() => setMobileOpen(false)}
            style={({ isActive }) => ({
              display:'flex', alignItems:'center', gap:9,
              padding:'9px 10px', borderRadius:8,
              textDecoration:'none', transition:'all 0.12s',
              background: isActive ? 'rgba(255,255,255,0.08)' : 'transparent',
              borderLeft: isActive ? `2px solid ${C.blue}` : '2px solid transparent',
              color: isActive ? C.text : C.textSub,
            })}>
            {({ isActive }) => (
              <>
                <Icon style={{ width:15,height:15 }} />
                <span style={{ fontSize:12,fontWeight: isActive ? 700 : 500 }}>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User */}
      <div style={{ padding:'12px 10px', borderTop:`1px solid ${C.divider}` }}>
        <div style={{ display:'flex',alignItems:'center',gap:8,padding:'8px 8px',marginBottom:6 }}>
          <div style={{ width:26,height:26,borderRadius:6,background:'rgba(255,255,255,0.12)',
            display:'flex',alignItems:'center',justifyContent:'center',fontSize:10,fontWeight:900,color:C.text,flexShrink:0 }}>
            {(user?.name||'C')[0].toUpperCase()}
          </div>
          <div style={{ minWidth:0 }}>
            <p style={{ fontSize:11,fontWeight:700,color:C.text,margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>
              {user?.name||'SitePe CEO'}
            </p>
            <p style={{ fontSize:9,color:C.textMuted,margin:0 }}>Platform Admin</p>
          </div>
        </div>
        <button onClick={() => signOutAll().finally(() => { logout(); navigate('/login'); })}
          style={{ width:'100%',display:'flex',alignItems:'center',gap:6,padding:'7px 10px',borderRadius:7,
            border:`1px solid ${C.border}`,background:'transparent',
            fontSize:11,fontWeight:600,color:C.textMuted,cursor:'pointer',transition:'all 0.12s' }}
          onMouseEnter={e=>{e.currentTarget.style.color=C.text;e.currentTarget.style.background=C.bgHover;}}
          onMouseLeave={e=>{e.currentTarget.style.color=C.textMuted;e.currentTarget.style.background='transparent';}}>
          <LogOut style={{ width:12,height:12 }} />Logout
        </button>
      </div>
    </div>
  );

  return (
    <div style={{ display:'flex', height:'100vh', background:C.bg }}>
      {/* Desktop sidebar — fixed left */}
      <div className="hidden lg:flex" style={{ width:220, flexShrink:0, height:'100vh', position:'sticky', top:0 }}>
        <Sidebar />
      </div>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div style={{ position:'fixed',inset:0,zIndex:200 }}>
          <div style={{ position:'absolute',inset:0,background:'rgba(0,0,0,0.8)' }} onClick={() => setMobileOpen(false)} />
          <div style={{ position:'absolute',left:0,top:0,height:'100%',width:220,zIndex:201 }}><Sidebar /></div>
        </div>
      )}

      {/* Main content — scrollable */}
      <div style={{ flex:1, display:'flex', flexDirection:'column', minWidth:0, overflowX:'hidden', overflowY:'auto' }}>
        {/* Mobile top bar */}
        <div className="lg:hidden" style={{ display:'flex',alignItems:'center',justifyContent:'space-between',
          padding:'12px 16px',borderBottom:`1px solid ${C.border}`,flexShrink:0 }}>
          <button className="tap-32 justify-center" onClick={() => setMobileOpen(true)}
            style={{ background:'none',border:'none',color:C.text,cursor:'pointer' }}>
            <Menu style={{ width:18,height:18 }} />
          </button>
          <p style={{ fontSize:13,fontWeight:800,color:C.text,margin:0 }}>CEO Control</p>
          <div style={{ width:18 }}/>
        </div>

        {/* Page content — THIS IS THE SCROLL CONTAINER */}
        <main style={{
          flex:1,
          overflowY:'auto',
          overflowX:'hidden',
          padding:'28px 32px',
          WebkitOverflowScrolling:'touch',
        }}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default CeoLayout;
