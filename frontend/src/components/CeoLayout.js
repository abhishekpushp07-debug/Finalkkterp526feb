import React, { useState } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, Building2, Bell, LogOut,
  TrendingUp, Menu, X, Shield
} from 'lucide-react';

const CEO_NAV = [
  { path:'/ceo',           icon:LayoutDashboard, label:'Command Center', exact:true },
  { path:'/ceo/companies', icon:Building2,        label:'Companies' },
  { path:'/ceo/alerts',    icon:Bell,             label:'Alerts & Risk' },
];

const CeoLayout = () => {
  const { user, logout } = useAuth();
  const navigate  = useNavigate();
  const [sideOpen, setSideOpen] = useState(false);

  const sidebarContent = (
    <div style={{
      width:240, height:'100%', display:'flex', flexDirection:'column',
      background:'linear-gradient(180deg,#080810 0%,#0f0820 50%,#080810 100%)',
      borderRight:'1px solid rgba(245,158,11,0.12)',
    }}>
      {/* Logo */}
      <div style={{ padding:'24px 20px 20px', borderBottom:'1px solid rgba(245,158,11,0.08)' }}>
        <div style={{ display:'flex', alignItems:'center', gap:10 }}>
          <div style={{ width:36,height:36,borderRadius:10,
            background:'linear-gradient(135deg,#f59e0b,#d97706)',
            padding:2,boxShadow:'0 0 20px rgba(245,158,11,0.4)' }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width:'100%',height:'100%',borderRadius:8,display:'block' }} />
          </div>
          <div>
            <p style={{ fontSize:13,fontWeight:900,color:'#fff',margin:0 }}>
              <span style={{ color:'#f59e0b' }}>site</span>pe
            </p>
            <div style={{ display:'flex',alignItems:'center',gap:4 }}>
              <Shield style={{ width:9,height:9,color:'#f59e0b' }} />
              <p style={{ fontSize:8,color:'rgba(245,158,11,0.6)',margin:0,fontWeight:800,letterSpacing:'0.1em' }}>CEO CONTROL</p>
            </div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex:1, padding:'16px 10px', display:'flex', flexDirection:'column', gap:2 }}>
        {CEO_NAV.map(({ path, icon:Icon, label, exact }) => (
          <NavLink key={path} to={path} end={exact}
            style={({ isActive }) => ({
              display:'flex', alignItems:'center', gap:10,
              padding:'10px 12px', borderRadius:10,
              textDecoration:'none', transition:'all 0.15s',
              background: isActive ? 'linear-gradient(135deg,rgba(245,158,11,0.2),rgba(217,119,6,0.12))' : 'transparent',
              border: isActive ? '1px solid rgba(245,158,11,0.25)' : '1px solid transparent',
              color: isActive ? '#f59e0b' : 'rgba(255,255,255,0.45)',
            })}>
            {({ isActive }) => (
              <>
                <Icon style={{ width:16,height:16 }} />
                <span style={{ fontSize:12,fontWeight: isActive ? 800 : 500 }}>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User + Logout */}
      <div style={{ padding:'14px 12px', borderTop:'1px solid rgba(245,158,11,0.08)' }}>
        <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:10 }}>
          <div style={{ width:30,height:30,borderRadius:8,
            background:'linear-gradient(135deg,#f59e0b,#d97706)',
            display:'flex',alignItems:'center',justifyContent:'center',fontSize:11,fontWeight:900,color:'#1a0c00' }}>
            {(user?.name||'C')[0].toUpperCase()}
          </div>
          <div>
            <p style={{ fontSize:11,fontWeight:700,color:'#fff',margin:0 }}>{user?.name||'CEO'}</p>
            <p style={{ fontSize:9,color:'rgba(245,158,11,0.5)',margin:0 }}>SitePe Platform</p>
          </div>
        </div>
        <button onClick={() => { logout(); navigate('/login'); }}
          style={{ width:'100%',display:'flex',alignItems:'center',gap:6,padding:'8px 10px',borderRadius:8,
            border:'1px solid rgba(245,158,11,0.15)',background:'transparent',
            fontSize:11,fontWeight:600,color:'rgba(255,255,255,0.4)',cursor:'pointer',transition:'all 0.15s' }}
          onMouseEnter={e=>{e.currentTarget.style.color='#f59e0b';e.currentTarget.style.borderColor='rgba(245,158,11,0.3)';}}
          onMouseLeave={e=>{e.currentTarget.style.color='rgba(255,255,255,0.4)';e.currentTarget.style.borderColor='rgba(245,158,11,0.15)';}}>
          <LogOut style={{ width:13,height:13 }} />Logout
        </button>
      </div>
    </div>
  );

  return (
    <div style={{ display:'flex', minHeight:'100vh',
      background:'linear-gradient(150deg,#0a0812 0%,#0f0c18 50%,#080810 100%)' }}>
      {/* Desktop Sidebar */}
      <div className="hidden lg:flex" style={{ position:'fixed',left:0,top:0,height:'100vh',zIndex:50 }}>
        {sidebarContent}
      </div>

      {/* Mobile sidebar */}
      {sideOpen && (
        <div style={{ position:'fixed',inset:0,zIndex:100 }}>
          <div style={{ position:'absolute',inset:0,background:'rgba(0,0,0,0.7)' }} onClick={() => setSideOpen(false)} />
          <div style={{ position:'absolute',left:0,top:0,height:'100%' }}>
            {sidebarContent}
          </div>
        </div>
      )}

      {/* Mobile top bar */}
      <div className="lg:hidden" style={{ position:'fixed',top:0,left:0,right:0,zIndex:40,
        background:'rgba(8,8,16,0.95)',borderBottom:'1px solid rgba(245,158,11,0.12)',
        padding:'12px 16px',display:'flex',alignItems:'center',justifyContent:'space-between' }}>
        <button onClick={() => setSideOpen(true)} style={{ background:'none',border:'none',color:'#f59e0b',cursor:'pointer' }}>
          <Menu style={{ width:20,height:20 }} />
        </button>
        <p style={{ fontSize:13,fontWeight:900,color:'#f59e0b',margin:0 }}>CEO Control</p>
        <div style={{ width:20 }}/>
      </div>

      {/* Main content */}
      <main style={{ flex:1, marginLeft:240, padding:'28px 28px',
        overflowX:'hidden', WebkitOverflowScrolling:'touch' }}
        className="lg:ml-60">
        <Outlet />
      </main>
    </div>
  );
};

export default CeoLayout;
