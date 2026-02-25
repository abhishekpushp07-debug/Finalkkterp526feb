import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2, CheckCircle, Shield, BarChart3, Zap } from 'lucide-react';
import { toast } from 'sonner';

/* ── Mughal jali / geometric ornament (inline SVG) ── */
const JaliPattern = () => (
  <svg width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style={{ position:'absolute',inset:0,opacity:0.07 }}>
    <defs>
      <pattern id="jali" x="0" y="0" width="60" height="60" patternUnits="userSpaceOnUse">
        {/* Octagonal star lattice — Mughal jali inspired */}
        <circle cx="30" cy="30" r="12" fill="none" stroke="#d97706" strokeWidth="0.6"/>
        <circle cx="30" cy="30" r="6" fill="none" stroke="#d97706" strokeWidth="0.4"/>
        <line x1="18" y1="30" x2="42" y2="30" stroke="#d97706" strokeWidth="0.4"/>
        <line x1="30" y1="18" x2="30" y2="42" stroke="#d97706" strokeWidth="0.4"/>
        <line x1="21.5" y1="21.5" x2="38.5" y2="38.5" stroke="#d97706" strokeWidth="0.3"/>
        <line x1="38.5" y1="21.5" x2="21.5" y2="38.5" stroke="#d97706" strokeWidth="0.3"/>
        <rect x="0" y="0" width="60" height="60" fill="none" stroke="#d97706" strokeWidth="0.2" strokeDasharray="3 3"/>
        <polygon points="30,0 60,30 30,60 0,30" fill="none" stroke="#d97706" strokeWidth="0.3"/>
      </pattern>
    </defs>
    <rect width="100%" height="100%" fill="url(#jali)"/>
  </svg>
);

/* ── Arch frame element ── */
const ArchFrame = () => (
  <svg width="420" height="520" viewBox="0 0 420 520" fill="none" xmlns="http://www.w3.org/2000/svg"
    style={{ position:'absolute', top:'50%', left:'50%', transform:'translate(-50%,-50%)', opacity:0.12, pointerEvents:'none' }}>
    {/* Outer arch */}
    <path d="M40 520 L40 200 Q40 40 210 40 Q380 40 380 200 L380 520" stroke="url(#goldGrad)" strokeWidth="1.5" fill="none"/>
    {/* Inner arch */}
    <path d="M70 520 L70 210 Q70 80 210 80 Q350 80 350 210 L350 520" stroke="url(#goldGrad)" strokeWidth="0.8" fill="none"/>
    {/* Pillar details */}
    <rect x="40" y="490" width="340" height="1.5" fill="url(#goldGrad)" opacity="0.8"/>
    <rect x="60" y="480" width="300" height="0.8" fill="url(#goldGrad)" opacity="0.5"/>
    {/* Crown detail */}
    <path d="M155 40 Q210 10 265 40" stroke="url(#goldGrad)" strokeWidth="1.2" fill="none"/>
    <circle cx="210" cy="30" r="6" stroke="url(#goldGrad)" strokeWidth="1.2" fill="none"/>
    <circle cx="210" cy="30" r="2" fill="#d97706" opacity="0.6"/>
    <circle cx="155" cy="40" r="3" stroke="url(#goldGrad)" strokeWidth="1" fill="none"/>
    <circle cx="265" cy="40" r="3" stroke="url(#goldGrad)" strokeWidth="1" fill="none"/>
    {/* Pillar capitals */}
    <rect x="30" y="195" width="22" height="6" rx="3" fill="url(#goldGrad)" opacity="0.7"/>
    <rect x="368" y="195" width="22" height="6" rx="3" fill="url(#goldGrad)" opacity="0.7"/>
    <defs>
      <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#f59e0b"/>
        <stop offset="50%" stopColor="#fbbf24"/>
        <stop offset="100%" stopColor="#d97706"/>
      </linearGradient>
    </defs>
  </svg>
);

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
      toast.success('Welcome to your Empire!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div data-testid="login-page" style={{
      minHeight:'100vh', display:'flex',
      fontFamily:"'Manrope','Inter',sans-serif",
      /* ── Rajmahal warm background — deep maroon-plum, NOT black ── */
      background:'linear-gradient(145deg,#1a0c10 0%,#160c1e 30%,#1c1008 60%,#120818 100%)',
      position:'relative', overflow:'hidden',
    }}>

      {/* ── ORNAMENTAL BACKGROUND LAYERS ────────────────── */}
      <div style={{ position:'absolute',inset:0,pointerEvents:'none' }}>
        {/* Jali pattern */}
        <JaliPattern />

        {/* Warm gold bloom — center left */}
        <div style={{ position:'absolute',width:800,height:800,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(180,83,9,0.18) 0%,rgba(120,53,15,0.08) 40%,transparent 70%)',
          top:'10%',left:'-10%' }}/>
        {/* Crimson accent — top right */}
        <div style={{ position:'absolute',width:500,height:500,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(127,29,29,0.2) 0%,transparent 65%)',
          top:'-10%',right:'20%' }}/>
        {/* Deep amber glow — bottom */}
        <div style={{ position:'absolute',width:600,height:300,borderRadius:'50%',
          background:'radial-gradient(ellipse,rgba(146,64,14,0.15) 0%,transparent 70%)',
          bottom:'-5%',left:'25%' }}/>
        {/* Purple-indigo depth — right edge */}
        <div style={{ position:'absolute',width:400,height:600,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(76,29,149,0.12) 0%,transparent 65%)',
          top:'20%',right:'-5%' }}/>

        {/* Horizontal gold divider lines (floor of palace) */}
        <div style={{ position:'absolute',bottom:0,left:0,right:0,height:2,
          background:'linear-gradient(90deg,transparent,rgba(245,158,11,0.15),rgba(245,158,11,0.3),rgba(245,158,11,0.15),transparent)' }}/>
        <div style={{ position:'absolute',bottom:4,left:'20%',right:'20%',height:1,
          background:'linear-gradient(90deg,transparent,rgba(245,158,11,0.08),transparent)' }}/>

        {/* Subtle warm vignette */}
        <div style={{ position:'absolute',inset:0,
          background:'radial-gradient(ellipse at 50% 100%,rgba(180,83,9,0.08) 0%,transparent 60%)' }}/>
      </div>

      {/* ════════════════════════════════════════════════════
          LEFT — Grand Brand Statement
      ═══════════════════════════════════════════════════════ */}
      <div style={{ flex:'0 0 56%',display:'flex',flexDirection:'column',justifyContent:'center',
        padding:'56px 64px',position:'relative',zIndex:1 }}>

        {/* Logo */}
        <div style={{ display:'flex',alignItems:'center',gap:14,marginBottom:48 }}>
          <div style={{
            width:52,height:52,borderRadius:14,
            background:'linear-gradient(135deg,#f59e0b,#d97706,#b45309)',
            padding:3,
            boxShadow:'0 0 28px rgba(245,158,11,0.5),0 4px 16px rgba(180,83,9,0.3)',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width:'100%',height:'100%',borderRadius:11,display:'block' }} />
          </div>
          <div>
            <div style={{ fontSize:22,fontWeight:900,letterSpacing:'-0.03em',lineHeight:1 }}>
              <span style={{ color:'#fff' }}>site</span>
              <span style={{ background:'linear-gradient(135deg,#f59e0b,#fbbf24)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>pe</span>
            </div>
            <div style={{ fontSize:9,letterSpacing:'0.2em',color:'rgba(245,158,11,0.55)',fontWeight:700,textTransform:'uppercase',marginTop:2 }}>
              Construction ERP
            </div>
          </div>
        </div>

        {/* Royal badge */}
        <div style={{ display:'inline-flex',alignItems:'center',gap:8,padding:'5px 14px',borderRadius:20,
          background:'linear-gradient(135deg,rgba(180,83,9,0.2),rgba(245,158,11,0.1))',
          border:'1px solid rgba(245,158,11,0.25)',marginBottom:20,width:'fit-content' }}>
          <span style={{ fontSize:12 }}>👑</span>
          <span style={{ fontSize:10,fontWeight:800,color:'#fbbf24',letterSpacing:'0.12em' }}>
            TRUSTED BY 500+ COMPANIES
          </span>
        </div>

        {/* Headline */}
        <h1 style={{ fontSize:54,fontWeight:900,color:'#fff',margin:'0 0 16px',
          lineHeight:1.06,letterSpacing:'-0.03em' }}>
          Build Your<br/>
          <span style={{
            background:'linear-gradient(135deg,#f59e0b 0%,#fde68a 40%,#f59e0b 70%,#b45309 100%)',
            WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',
            display:'inline-block', position:'relative',
          }}>
            Golden Empire
          </span>
        </h1>
        <p style={{ fontSize:15,color:'rgba(255,230,180,0.45)',margin:'0 0 32px',
          lineHeight:1.7,maxWidth:420,fontWeight:400 }}>
          The complete construction management platform. Sites, bills, inventory & ledgers — all under one roof.
        </p>

        {/* Stats */}
        <div style={{ display:'flex',gap:0,marginBottom:32,borderRadius:14,overflow:'hidden',
          border:'1px solid rgba(245,158,11,0.15)',
          background:'linear-gradient(135deg,rgba(180,83,9,0.08),rgba(245,158,11,0.04))' }}>
          {[{n:'500+',l:'Companies'},{n:'50K+',l:'Records'},{n:'100+',l:'Reports'},{n:'99.9%',l:'Uptime'}].map((s,i)=>(
            <div key={i} style={{ flex:1,padding:'13px 0',textAlign:'center',
              borderRight:i<3?'1px solid rgba(245,158,11,0.1)':'none' }}>
              <p style={{ fontSize:19,fontWeight:900,color:'#f59e0b',margin:0,letterSpacing:'-0.02em',
                textShadow:'0 0 12px rgba(245,158,11,0.4)' }}>{s.n}</p>
              <p style={{ fontSize:8,color:'rgba(255,220,150,0.35)',margin:'3px 0 0',fontWeight:700,
                letterSpacing:'0.1em',textTransform:'uppercase' }}>{s.l}</p>
            </div>
          ))}
        </div>

        {/* Features */}
        <div style={{ display:'flex',flexDirection:'column',gap:9,marginBottom:40 }}>
          {['Real-time inventory tracking across all sites',
            'Complete bill, challan & payment management',
            '100+ powerful reports & dashboards',
            'Bank-grade security with role-based access'].map((f,i)=>(
            <div key={i} style={{ display:'flex',alignItems:'center',gap:10 }}>
              <div style={{ width:18,height:18,borderRadius:'50%',flexShrink:0,
                background:'linear-gradient(135deg,rgba(180,83,9,0.3),rgba(245,158,11,0.2))',
                border:'1px solid rgba(245,158,11,0.3)',
                display:'flex',alignItems:'center',justifyContent:'center' }}>
                <CheckCircle style={{ width:9,height:9,color:'#f59e0b' }} />
              </div>
              <span style={{ fontSize:13,color:'rgba(255,220,160,0.5)',fontWeight:500 }}>{f}</span>
            </div>
          ))}
        </div>

        {/* CTA Cards */}
        <div>
          <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:14 }}>
            <div style={{ height:1,width:20,background:'rgba(245,158,11,0.3)' }}/>
            <span style={{ fontSize:10,fontWeight:700,color:'rgba(245,158,11,0.4)',letterSpacing:'0.15em',textTransform:'uppercase' }}>
              New to SitePe?
            </span>
            <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(245,158,11,0.3),transparent)' }}/>
          </div>

          <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:12 }}>

            {/* Create Company — rich gold */}
            <Link to="/signup/company" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:18,padding:'20px 18px',
                background:'linear-gradient(145deg,#92400e 0%,#b45309 30%,#d97706 65%,#f59e0b 100%)',
                boxShadow:'0 12px 36px rgba(180,83,9,0.35),0 4px 14px rgba(245,158,11,0.2),inset 0 1px 0 rgba(255,255,255,0.15)',
                cursor:'pointer',transition:'all 0.25s',
                position:'relative',overflow:'hidden',
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px) scale(1.01)';e.currentTarget.style.boxShadow='0 20px 48px rgba(180,83,9,0.45),0 6px 20px rgba(245,158,11,0.3)';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0) scale(1)';e.currentTarget.style.boxShadow='0 12px 36px rgba(180,83,9,0.35),0 4px 14px rgba(245,158,11,0.2),inset 0 1px 0 rgba(255,255,255,0.15)';}}>
                {/* Shimmer sweep */}
                <div style={{ position:'absolute',top:0,left:'-80%',width:'50%',height:'100%',
                  background:'linear-gradient(105deg,transparent,rgba(255,255,255,0.2),transparent)',
                  pointerEvents:'none' }}/>
                {/* Ornament dot */}
                <div style={{ position:'absolute',top:12,right:14,width:6,height:6,borderRadius:'50%',
                  background:'rgba(255,255,255,0.4)',boxShadow:'0 0 8px rgba(255,255,255,0.3)' }}/>
                <div style={{ fontSize:28,marginBottom:10 }}>🏗️</div>
                <p style={{ fontSize:15,fontWeight:900,color:'#fff',margin:'0 0 5px',
                  letterSpacing:'-0.02em',textShadow:'0 1px 4px rgba(0,0,0,0.2)' }}>
                  Create Company
                </p>
                <p style={{ fontSize:10,color:'rgba(255,255,255,0.7)',margin:'0 0 14px',lineHeight:1.45 }}>
                  Launch your construction empire. Free to start.
                </p>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,fontWeight:800,color:'rgba(255,255,255,0.95)',
                    padding:'5px 12px',borderRadius:20,background:'rgba(0,0,0,0.25)',
                    backdropFilter:'blur(8px)' }}>
                    Get Started Free
                  </span>
                  <ArrowRight style={{ width:15,height:15,color:'rgba(255,255,255,0.8)' }} />
                </div>
              </div>
            </Link>

            {/* Join Team — warm dark marble */}
            <Link to="/signup/employee" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:18,padding:'20px 18px',
                background:'linear-gradient(145deg,rgba(90,30,20,0.5),rgba(60,20,40,0.4))',
                border:'1.5px solid rgba(245,158,11,0.25)',
                backdropFilter:'blur(20px)',
                boxShadow:'0 8px 32px rgba(0,0,0,0.3),inset 0 1px 0 rgba(245,158,11,0.08)',
                cursor:'pointer',transition:'all 0.25s',
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px) scale(1.01)';e.currentTarget.style.borderColor='rgba(245,158,11,0.5)';e.currentTarget.style.background='linear-gradient(145deg,rgba(120,45,20,0.55),rgba(80,25,50,0.45))';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0) scale(1)';e.currentTarget.style.borderColor='rgba(245,158,11,0.25)';e.currentTarget.style.background='linear-gradient(145deg,rgba(90,30,20,0.5),rgba(60,20,40,0.4))';}}>
                <div style={{ position:'absolute',top:12,right:14,width:6,height:6,borderRadius:'50%',
                  background:'rgba(245,158,11,0.4)',boxShadow:'0 0 8px rgba(245,158,11,0.3)' }}/>
                <div style={{ fontSize:28,marginBottom:10 }}>👷</div>
                <p style={{ fontSize:15,fontWeight:900,color:'#fff',margin:'0 0 5px',letterSpacing:'-0.02em' }}>
                  Join Team
                </p>
                <p style={{ fontSize:10,color:'rgba(255,220,160,0.45)',margin:'0 0 14px',lineHeight:1.45 }}>
                  Have a company code? Join your team now.
                </p>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,fontWeight:800,color:'#f59e0b',
                    padding:'5px 12px',borderRadius:20,background:'rgba(245,158,11,0.12)',
                    border:'1px solid rgba(245,158,11,0.2)' }}>
                    Join Now
                  </span>
                  <ArrowRight style={{ width:15,height:15,color:'rgba(245,158,11,0.6)' }} />
                </div>
              </div>
            </Link>
          </div>
        </div>
      </div>

      {/* ════════════════════════════════════════════════════
          RIGHT — Login + Arch ornament
      ═══════════════════════════════════════════════════════ */}
      <div style={{ flex:'0 0 44%',display:'flex',alignItems:'center',justifyContent:'center',
        padding:'48px 52px',position:'relative',zIndex:1 }}>

        {/* Arch ornament behind form */}
        <ArchFrame />

        {/* Gold vertical divider */}
        <div style={{ position:'absolute',left:0,top:'10%',height:'80%',width:1,
          background:'linear-gradient(to bottom,transparent,rgba(245,158,11,0.25),rgba(245,158,11,0.4),rgba(245,158,11,0.25),transparent)' }}/>

        <div style={{ width:'100%',maxWidth:380,position:'relative',zIndex:2 }}>

          {/* Form header */}
          <div style={{ marginBottom:28,textAlign:'center' }}>
            {/* Gold ornament above title */}
            <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:8,marginBottom:14 }}>
              <div style={{ height:1,width:30,background:'linear-gradient(to right,transparent,rgba(245,158,11,0.4))' }}/>
              <span style={{ fontSize:14,color:'rgba(245,158,11,0.5)' }}>✦</span>
              <div style={{ height:1,width:30,background:'linear-gradient(to left,transparent,rgba(245,158,11,0.4))' }}/>
            </div>
            <h2 style={{ fontSize:26,fontWeight:900,color:'#fff',margin:'0 0 7px',letterSpacing:'-0.02em' }}>
              Welcome Back
            </h2>
            <p style={{ fontSize:12,color:'rgba(255,200,130,0.4)',margin:0 }}>
              Sign in to your command center
            </p>
          </div>

          {/* Login card */}
          <div style={{
            background:'linear-gradient(145deg,rgba(80,30,15,0.4),rgba(40,15,30,0.5))',
            borderRadius:22,
            padding:'30px 26px',
            border:'1px solid rgba(245,158,11,0.18)',
            boxShadow:'0 0 0 1px rgba(245,158,11,0.06),0 24px 64px rgba(0,0,0,0.5),inset 0 1px 0 rgba(245,158,11,0.08)',
            backdropFilter:'blur(28px)',
          }}>

            {/* Company code */}
            <div style={{ marginBottom:18 }}>
              <Label style={{ fontSize:9,fontWeight:800,color:'rgba(245,158,11,0.55)',
                letterSpacing:'0.14em',textTransform:'uppercase',display:'block',marginBottom:8 }}>
                Company Code
              </Label>
              <div style={{ position:'relative' }}>
                <Building2 style={{ position:'absolute',left:13,top:'50%',transform:'translateY(-50%)',
                  width:15,height:15,color:focusedField==='code'?'#f59e0b':'rgba(245,158,11,0.3)',transition:'color 0.2s' }}/>
                <Input id="companyCode" type="text" placeholder="4-digit code"
                  value={formData.companyCode}
                  onChange={e=>setFormData({...formData,companyCode:e.target.value})}
                  onFocus={()=>setFocusedField('code')} onBlur={()=>setFocusedField(null)}
                  required maxLength={4} data-testid="login-company-code"
                  style={{
                    width:'100%',height:46,paddingLeft:40,fontSize:18,fontWeight:700,letterSpacing:'0.25em',
                    background:'rgba(245,158,11,0.04)',
                    border:focusedField==='code'?'1.5px solid rgba(245,158,11,0.6)':'1.5px solid rgba(245,158,11,0.15)',
                    borderRadius:11,color:'#fff',outline:'none',
                    boxShadow:focusedField==='code'?'0 0 0 3px rgba(245,158,11,0.1),0 0 20px rgba(245,158,11,0.08)':'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Phone */}
            <div style={{ marginBottom:26 }}>
              <Label style={{ fontSize:9,fontWeight:800,color:'rgba(245,158,11,0.55)',
                letterSpacing:'0.14em',textTransform:'uppercase',display:'block',marginBottom:8 }}>
                Phone Number
              </Label>
              <div style={{ position:'relative' }}>
                <Phone style={{ position:'absolute',left:13,top:'50%',transform:'translateY(-50%)',
                  width:15,height:15,color:focusedField==='phone'?'#f59e0b':'rgba(245,158,11,0.3)',transition:'color 0.2s' }}/>
                <Input id="phone" type="tel" placeholder="Your registered phone"
                  value={formData.phone}
                  onChange={e=>setFormData({...formData,phone:e.target.value})}
                  onFocus={()=>setFocusedField('phone')} onBlur={()=>setFocusedField(null)}
                  required data-testid="login-phone"
                  style={{
                    width:'100%',height:46,paddingLeft:40,fontSize:14,fontWeight:500,
                    background:'rgba(245,158,11,0.04)',
                    border:focusedField==='phone'?'1.5px solid rgba(245,158,11,0.6)':'1.5px solid rgba(245,158,11,0.15)',
                    borderRadius:11,color:'#fff',outline:'none',
                    boxShadow:focusedField==='phone'?'0 0 0 3px rgba(245,158,11,0.1),0 0 20px rgba(245,158,11,0.08)':'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Sign In */}
            <button type="button" onClick={handleSubmit} disabled={loading}
              data-testid="login-submit"
              style={{
                width:'100%',height:50,borderRadius:13,border:'none',
                background:loading?'rgba(245,158,11,0.35)':'linear-gradient(135deg,#d97706 0%,#f59e0b 45%,#fbbf24 100%)',
                color:'#1a0c00',fontSize:14,fontWeight:900,
                cursor:loading?'wait':'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',gap:8,
                boxShadow:loading?'none':'0 8px 28px rgba(245,158,11,0.4),0 2px 8px rgba(180,83,9,0.3)',
                transition:'all 0.2s',letterSpacing:'0.02em',
              }}
              onMouseEnter={e=>{if(!loading){e.currentTarget.style.transform='translateY(-1px)';e.currentTarget.style.boxShadow='0 14px 36px rgba(245,158,11,0.5)';} }}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 8px 28px rgba(245,158,11,0.4)'; }}>
              {loading
                ? <Loader2 style={{ width:17,height:17,animation:'spin 1s linear infinite' }} />
                : <>Enter Your Empire <ArrowRight style={{ width:15,height:15 }} /></>
              }
            </button>
          </div>

          {/* Trust row */}
          <div style={{ display:'flex',justifyContent:'center',gap:22,marginTop:20 }}>
            {[{icon:Shield,l:'Secure'},{icon:Zap,l:'Fast'},{icon:BarChart3,l:'Powerful'}].map(({icon:Icon,l},i)=>(
              <div key={i} style={{ display:'flex',alignItems:'center',gap:5 }}>
                <Icon style={{ width:11,height:11,color:'rgba(245,158,11,0.4)' }} />
                <span style={{ fontSize:10,color:'rgba(255,200,120,0.25)',fontWeight:600 }}>{l}</span>
              </div>
            ))}
          </div>

          <p style={{ textAlign:'center',fontSize:10,color:'rgba(255,180,80,0.15)',marginTop:16,lineHeight:1.6 }}>
            By signing in you agree to our{' '}
            <span style={{ color:'rgba(245,158,11,0.3)',cursor:'pointer' }}>Terms</span>
            {' & '}
            <span style={{ color:'rgba(245,158,11,0.3)',cursor:'pointer' }}>Privacy Policy</span>
          </p>
        </div>
      </div>

      <style>{`
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: rgba(245,158,11,0.2) !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
