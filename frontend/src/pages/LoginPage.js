import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2, CheckCircle, Shield, BarChart3, Zap } from 'lucide-react';
import { toast } from 'sonner';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({ companyCode: '', phone: '' });
  const [focusedField, setFocusedField] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(formData.companyCode, formData.phone);
      toast.success('Welcome back!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div data-testid="login-page" style={{
      minHeight: '100vh',
      display: 'flex',
      fontFamily: "'Manrope','Inter',sans-serif",
      background: '#080810',
      position: 'relative',
      overflow: 'hidden',
    }}>

      {/* ── GOLDEN AURORA BLOBS ────────────────────────────── */}
      <div style={{ position:'absolute', inset:0, pointerEvents:'none', overflow:'hidden' }}>
        {/* Main gold glow — top left */}
        <div style={{ position:'absolute', width:700, height:700, borderRadius:'50%',
          background:'radial-gradient(circle,rgba(245,158,11,0.12) 0%,transparent 65%)',
          top:-200, left:-100 }}/>
        {/* Secondary amber — bottom right */}
        <div style={{ position:'absolute', width:600, height:600, borderRadius:'50%',
          background:'radial-gradient(circle,rgba(217,119,6,0.1) 0%,transparent 65%)',
          bottom:-150, right:-100 }}/>
        {/* Teal accent — mid */}
        <div style={{ position:'absolute', width:400, height:400, borderRadius:'50%',
          background:'radial-gradient(circle,rgba(20,184,166,0.06) 0%,transparent 65%)',
          top:'40%', left:'30%' }}/>
        {/* Grid overlay */}
        <div style={{ position:'absolute', inset:0,
          backgroundImage:'linear-gradient(rgba(245,158,11,0.025) 1px,transparent 1px),linear-gradient(90deg,rgba(245,158,11,0.025) 1px,transparent 1px)',
          backgroundSize:'60px 60px' }}/>
        {/* Vignette */}
        <div style={{ position:'absolute', inset:0, background:'radial-gradient(ellipse at center,transparent 50%,rgba(8,8,16,0.7) 100%)' }}/>
      </div>

      {/* ════════════════════════════════════════════════════
          LEFT — Brand + CTA
      ═══════════════════════════════════════════════════════ */}
      <div style={{
        flex:'0 0 55%', display:'flex', flexDirection:'column',
        justifyContent:'center', padding:'60px 64px',
        position:'relative', zIndex:1,
      }}>

        {/* Logo + wordmark */}
        <div style={{ display:'flex', alignItems:'center', gap:14, marginBottom:52 }}>
          <div style={{
            width:52, height:52, borderRadius:14,
            background:'linear-gradient(135deg,#f59e0b,#d97706,#b45309)',
            padding:3,
            boxShadow:'0 0 32px rgba(245,158,11,0.4), 0 4px 16px rgba(245,158,11,0.2)',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe"
              style={{ width:'100%',height:'100%',borderRadius:11,display:'block' }} />
          </div>
          <div>
            <div style={{ fontSize:22, fontWeight:900, letterSpacing:'-0.03em', lineHeight:1 }}>
              <span style={{ color:'#fff' }}>site</span>
              <span style={{ background:'linear-gradient(135deg,#f59e0b,#fbbf24)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent' }}>pe</span>
            </div>
            <div style={{ fontSize:9, letterSpacing:'0.2em', color:'rgba(245,158,11,0.6)', fontWeight:700, textTransform:'uppercase', marginTop:2 }}>Construction ERP</div>
          </div>
        </div>

        {/* Main headline */}
        <div style={{ marginBottom:28 }}>
          <div style={{ display:'inline-flex', alignItems:'center', gap:8, padding:'4px 14px', borderRadius:20,
            background:'rgba(245,158,11,0.1)', border:'1px solid rgba(245,158,11,0.25)', marginBottom:18 }}>
            <div style={{ width:6,height:6,borderRadius:'50%',background:'#f59e0b',boxShadow:'0 0 8px #f59e0b' }}/>
            <span style={{ fontSize:10,fontWeight:800,color:'#f59e0b',letterSpacing:'0.12em' }}>TRUSTED BY 500+ COMPANIES</span>
          </div>

          <h1 style={{ fontSize:52, fontWeight:900, color:'#fff', margin:'0 0 14px',
            lineHeight:1.08, letterSpacing:'-0.03em' }}>
            Build Your<br/>
            <span style={{
              background:'linear-gradient(135deg,#f59e0b 0%,#fbbf24 40%,#fde68a 70%,#f59e0b 100%)',
              WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent',
              display:'inline-block',
            }}>
              Golden Empire
            </span>
          </h1>
          <p style={{ fontSize:16, color:'rgba(255,255,255,0.45)', margin:0, lineHeight:1.65, maxWidth:440, fontWeight:400 }}>
            The complete construction management platform. Sites, bills, inventory, ledgers — all in one powerful ERP.
          </p>
        </div>

        {/* Stats */}
        <div style={{ display:'flex', gap:0, marginBottom:36, borderRadius:16, overflow:'hidden',
          border:'1px solid rgba(245,158,11,0.12)', background:'rgba(245,158,11,0.04)' }}>
          {[
            { n:'500+', l:'Companies' },
            { n:'50K+', l:'Records' },
            { n:'100+', l:'Reports' },
            { n:'99.9%', l:'Uptime' },
          ].map((s,i)=>(
            <div key={i} style={{ flex:1, padding:'14px 0', textAlign:'center',
              borderRight: i<3 ? '1px solid rgba(245,158,11,0.1)' : 'none' }}>
              <p style={{ fontSize:20,fontWeight:900,color:'#f59e0b',margin:0,letterSpacing:'-0.02em' }}>{s.n}</p>
              <p style={{ fontSize:9,color:'rgba(255,255,255,0.35)',margin:'3px 0 0',fontWeight:600,letterSpacing:'0.08em',textTransform:'uppercase' }}>{s.l}</p>
            </div>
          ))}
        </div>

        {/* Feature list */}
        <div style={{ display:'flex', flexDirection:'column', gap:10, marginBottom:44 }}>
          {[
            'Real-time inventory tracking across all sites',
            'Complete bill, challan & payment management',
            '100+ powerful reports & dashboards',
            'Bank-grade security with role-based access',
          ].map((f,i)=>(
            <div key={i} style={{ display:'flex', alignItems:'center', gap:10 }}>
              <div style={{ width:18,height:18,borderRadius:'50%',background:'rgba(245,158,11,0.15)',
                display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
                <CheckCircle style={{ width:10,height:10,color:'#f59e0b' }} />
              </div>
              <span style={{ fontSize:13,color:'rgba(255,255,255,0.55)',fontWeight:500 }}>{f}</span>
            </div>
          ))}
        </div>

        {/* CTA Cards */}
        <div>
          <p style={{ fontSize:11,fontWeight:700,color:'rgba(255,255,255,0.25)',letterSpacing:'0.12em',
            textTransform:'uppercase',marginBottom:14 }}>New to SitePe?</p>
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:12 }}>

            {/* Create Company — GOLD */}
            <Link to="/signup/company" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:18, padding:'20px 18px',
                background:'linear-gradient(135deg,#f59e0b 0%,#d97706 50%,#b45309 100%)',
                boxShadow:'0 12px 40px rgba(245,158,11,0.3), 0 4px 16px rgba(245,158,11,0.15)',
                cursor:'pointer', transition:'all 0.2s',
                position:'relative', overflow:'hidden',
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px)';e.currentTarget.style.boxShadow='0 20px 50px rgba(245,158,11,0.4)';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 12px 40px rgba(245,158,11,0.3)';}}>
                {/* Shine effect */}
                <div style={{ position:'absolute',top:0,left:'-100%',width:'60%',height:'100%',
                  background:'linear-gradient(90deg,transparent,rgba(255,255,255,0.15),transparent)',
                  transform:'skewX(-20deg)',pointerEvents:'none' }}/>
                <div style={{ fontSize:28,marginBottom:10 }}>🏗️</div>
                <p style={{ fontSize:15,fontWeight:900,color:'#fff',margin:'0 0 4px',letterSpacing:'-0.02em' }}>
                  Create Company
                </p>
                <p style={{ fontSize:10,color:'rgba(255,255,255,0.75)',margin:'0 0 14px',lineHeight:1.4 }}>
                  Launch your construction empire. Free to start.
                </p>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,fontWeight:800,color:'rgba(255,255,255,0.9)',
                    padding:'5px 12px',borderRadius:20,background:'rgba(0,0,0,0.2)' }}>
                    Get Started Free
                  </span>
                  <ArrowRight style={{ width:16,height:16,color:'rgba(255,255,255,0.8)' }} />
                </div>
              </div>
            </Link>

            {/* Join Team — DARK GLASS */}
            <Link to="/signup/employee" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:18, padding:'20px 18px',
                background:'rgba(255,255,255,0.04)',
                border:'1.5px solid rgba(245,158,11,0.2)',
                backdropFilter:'blur(20px)',
                boxShadow:'0 8px 32px rgba(0,0,0,0.3)',
                cursor:'pointer', transition:'all 0.2s',
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px)';e.currentTarget.style.borderColor='rgba(245,158,11,0.5)';e.currentTarget.style.background='rgba(245,158,11,0.06)';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.borderColor='rgba(245,158,11,0.2)';e.currentTarget.style.background='rgba(255,255,255,0.04)';}}>
                <div style={{ fontSize:28,marginBottom:10 }}>👷</div>
                <p style={{ fontSize:15,fontWeight:900,color:'#fff',margin:'0 0 4px',letterSpacing:'-0.02em' }}>
                  Join Team
                </p>
                <p style={{ fontSize:10,color:'rgba(255,255,255,0.45)',margin:'0 0 14px',lineHeight:1.4 }}>
                  Have a company code? Join your team now.
                </p>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,fontWeight:800,color:'#f59e0b',
                    padding:'5px 12px',borderRadius:20,background:'rgba(245,158,11,0.1)' }}>
                    Join Now
                  </span>
                  <ArrowRight style={{ width:16,height:16,color:'rgba(245,158,11,0.6)' }} />
                </div>
              </div>
            </Link>
          </div>
        </div>
      </div>

      {/* ════════════════════════════════════════════════════
          RIGHT — Login Form
      ═══════════════════════════════════════════════════════ */}
      <div style={{
        flex:'0 0 45%', display:'flex', alignItems:'center', justifyContent:'center',
        padding:'48px 56px', position:'relative', zIndex:1,
      }}>
        {/* Golden vertical divider line */}
        <div style={{ position:'absolute', left:0, top:'15%', height:'70%', width:1,
          background:'linear-gradient(to bottom,transparent,rgba(245,158,11,0.3),transparent)' }}/>

        <div style={{ width:'100%', maxWidth:400 }}>

          {/* Form header */}
          <div style={{ marginBottom:32 }}>
            <h2 style={{ fontSize:28,fontWeight:900,color:'#fff',margin:'0 0 8px',letterSpacing:'-0.02em' }}>
              Welcome back
            </h2>
            <p style={{ fontSize:13,color:'rgba(255,255,255,0.35)',margin:0 }}>
              Sign in to your command center
            </p>
          </div>

          {/* Login card */}
          <div style={{
            background:'rgba(255,255,255,0.04)',
            borderRadius:24,
            padding:'32px 28px',
            border:'1px solid rgba(245,158,11,0.15)',
            boxShadow:'0 0 0 1px rgba(245,158,11,0.05), 0 24px 64px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.06)',
            backdropFilter:'blur(24px)',
          }}>

            {/* Company Code */}
            <div style={{ marginBottom:20 }}>
              <Label style={{ fontSize:10,fontWeight:700,color:'rgba(255,255,255,0.45)',
                letterSpacing:'0.12em',textTransform:'uppercase',display:'block',marginBottom:8 }}>
                Company Code
              </Label>
              <div style={{ position:'relative' }}>
                <Building2 style={{ position:'absolute',left:13,top:'50%',transform:'translateY(-50%)',
                  width:16,height:16,color: focusedField==='code'?'#f59e0b':'rgba(255,255,255,0.3)',
                  transition:'color 0.2s' }}/>
                <Input
                  id="companyCode"
                  type="text"
                  placeholder="4-digit code"
                  value={formData.companyCode}
                  onChange={e => setFormData({ ...formData, companyCode: e.target.value })}
                  onFocus={() => setFocusedField('code')}
                  onBlur={() => setFocusedField(null)}
                  required maxLength={4}
                  data-testid="login-company-code"
                  style={{
                    width:'100%', height:48, paddingLeft:42, fontSize:18,
                    fontWeight:700, letterSpacing:'0.25em',
                    background:'rgba(255,255,255,0.05)',
                    border: focusedField==='code'
                      ? '1.5px solid rgba(245,158,11,0.6)'
                      : '1.5px solid rgba(255,255,255,0.1)',
                    borderRadius:12, color:'#fff', outline:'none',
                    boxShadow: focusedField==='code' ? '0 0 0 3px rgba(245,158,11,0.12),0 0 16px rgba(245,158,11,0.08)' : 'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Phone */}
            <div style={{ marginBottom:28 }}>
              <Label style={{ fontSize:10,fontWeight:700,color:'rgba(255,255,255,0.45)',
                letterSpacing:'0.12em',textTransform:'uppercase',display:'block',marginBottom:8 }}>
                Phone Number
              </Label>
              <div style={{ position:'relative' }}>
                <Phone style={{ position:'absolute',left:13,top:'50%',transform:'translateY(-50%)',
                  width:16,height:16,color: focusedField==='phone'?'#f59e0b':'rgba(255,255,255,0.3)',
                  transition:'color 0.2s' }}/>
                <Input
                  id="phone"
                  type="tel"
                  placeholder="Your registered phone"
                  value={formData.phone}
                  onChange={e => setFormData({ ...formData, phone: e.target.value })}
                  onFocus={() => setFocusedField('phone')}
                  onBlur={() => setFocusedField(null)}
                  required
                  data-testid="login-phone"
                  style={{
                    width:'100%', height:48, paddingLeft:42, fontSize:15, fontWeight:500,
                    background:'rgba(255,255,255,0.05)',
                    border: focusedField==='phone'
                      ? '1.5px solid rgba(245,158,11,0.6)'
                      : '1.5px solid rgba(255,255,255,0.1)',
                    borderRadius:12, color:'#fff', outline:'none',
                    boxShadow: focusedField==='phone' ? '0 0 0 3px rgba(245,158,11,0.12),0 0 16px rgba(245,158,11,0.08)' : 'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Sign In button */}
            <button
              type="button"
              onClick={handleSubmit}
              disabled={loading}
              data-testid="login-submit"
              style={{
                width:'100%', height:52, borderRadius:14, border:'none',
                background: loading
                  ? 'rgba(245,158,11,0.4)'
                  : 'linear-gradient(135deg,#f59e0b 0%,#d97706 50%,#b45309 100%)',
                color:'#fff', fontSize:14, fontWeight:800,
                cursor: loading ? 'wait' : 'pointer',
                display:'flex', alignItems:'center', justifyContent:'center', gap:8,
                boxShadow: loading ? 'none' : '0 8px 32px rgba(245,158,11,0.35), 0 2px 8px rgba(245,158,11,0.2)',
                transition:'all 0.2s',
                letterSpacing:'0.01em',
              }}
              onMouseEnter={e => { if(!loading){ e.currentTarget.style.transform='translateY(-1px)'; e.currentTarget.style.boxShadow='0 12px 40px rgba(245,158,11,0.45)'; }}}
              onMouseLeave={e => { e.currentTarget.style.transform='translateY(0)'; e.currentTarget.style.boxShadow='0 8px 32px rgba(245,158,11,0.35)'; }}>
              {loading
                ? <Loader2 style={{ width:18,height:18,animation:'spin 1s linear infinite' }} />
                : <>Sign In <ArrowRight style={{ width:16,height:16 }} /></>
              }
            </button>
          </div>

          {/* Trust badges */}
          <div style={{ display:'flex', justifyContent:'center', gap:20, marginTop:24 }}>
            {[
              { icon: Shield, label:'Secure' },
              { icon: Zap, label:'Fast' },
              { icon: BarChart3, label:'Powerful' },
            ].map(({icon:Icon,label},i) => (
              <div key={i} style={{ display:'flex',alignItems:'center',gap:5 }}>
                <Icon style={{ width:12,height:12,color:'rgba(245,158,11,0.5)' }} />
                <span style={{ fontSize:10,color:'rgba(255,255,255,0.25)',fontWeight:600 }}>{label}</span>
              </div>
            ))}
          </div>

          {/* Bottom text */}
          <p style={{ textAlign:'center',fontSize:11,color:'rgba(255,255,255,0.15)',marginTop:20,lineHeight:1.6 }}>
            By signing in you agree to our{' '}
            <span style={{ color:'rgba(245,158,11,0.4)',cursor:'pointer' }}>Terms</span>
            {' & '}
            <span style={{ color:'rgba(245,158,11,0.4)',cursor:'pointer' }}>Privacy Policy</span>
          </p>
        </div>
      </div>

      <style>{`
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: rgba(255,255,255,0.2) !important; }
        input { background-color: rgba(255,255,255,0.05) !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
