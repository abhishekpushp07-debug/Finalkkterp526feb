import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2, CheckCircle, Shield, BarChart3, Zap } from 'lucide-react';
import { toast } from 'sonner';

/* ── Light jali pattern ── */
const JaliLight = () => (
  <svg width="100%" height="100%" xmlns="http://www.w3.org/2000/svg"
    style={{ position:'absolute',inset:0,opacity:0.045 }}>
    <defs>
      <pattern id="jali2" x="0" y="0" width="60" height="60" patternUnits="userSpaceOnUse">
        <circle cx="30" cy="30" r="12" fill="none" stroke="#0d9488" strokeWidth="0.7"/>
        <circle cx="30" cy="30" r="6" fill="none" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="18" y1="30" x2="42" y2="30" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="30" y1="18" x2="30" y2="42" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="21.5" y1="21.5" x2="38.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <line x1="38.5" y1="21.5" x2="21.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <rect x="0" y="0" width="60" height="60" fill="none" stroke="#0d9488" strokeWidth="0.2" strokeDasharray="4 4"/>
        <polygon points="30,0 60,30 30,60 0,30" fill="none" stroke="#0d9488" strokeWidth="0.25"/>
      </pattern>
    </defs>
    <rect width="100%" height="100%" fill="url(#jali2)"/>
  </svg>
);

/* ── Light arch ornament ── */
const ArchLight = () => (
  <svg width="380" height="460" viewBox="0 0 380 460" fill="none" xmlns="http://www.w3.org/2000/svg"
    style={{ position:'absolute',top:'50%',left:'50%',transform:'translate(-50%,-50%)',opacity:0.09,pointerEvents:'none' }}>
    <defs>
      <linearGradient id="tealRainbow" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#0d9488"/>
        <stop offset="33%" stopColor="#7c3aed"/>
        <stop offset="66%" stopColor="#ec4899"/>
        <stop offset="100%" stopColor="#f97316"/>
      </linearGradient>
    </defs>
    <path d="M35 460 L35 185 Q35 35 190 35 Q345 35 345 185 L345 460" stroke="url(#tealRainbow)" strokeWidth="1.5" fill="none"/>
    <path d="M60 460 L60 195 Q60 70 190 70 Q320 70 320 195 L320 460" stroke="url(#tealRainbow)" strokeWidth="0.8" fill="none"/>
    <rect x="35" y="440" width="310" height="1.5" fill="url(#tealRainbow)" opacity="0.8"/>
    <path d="M140 35 Q190 8 240 35" stroke="url(#tealRainbow)" strokeWidth="1.2" fill="none"/>
    <circle cx="190" cy="24" r="6" stroke="url(#tealRainbow)" strokeWidth="1.2" fill="none"/>
    <circle cx="190" cy="24" r="2.5" fill="#0d9488" opacity="0.7"/>
    <circle cx="140" cy="35" r="3" stroke="url(#tealRainbow)" strokeWidth="1" fill="none"/>
    <circle cx="240" cy="35" r="3" stroke="url(#tealRainbow)" strokeWidth="1" fill="none"/>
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
      const result = await login(formData.companyCode, formData.phone);
      toast.success('Welcome back!');
      // CEO goes to command center, others go to dashboard
      const userData = result?.user || {};
      navigate(userData.is_ceo ? '/ceo' : '/dashboard');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div data-testid="login-page" style={{
      minHeight:'100vh', display:'flex',
      fontFamily:"'Manrope','Inter',sans-serif",
      /* Light teal-pearl-lavender palace */
      background:'linear-gradient(150deg,#f0fdfa 0%,#fdf4ff 35%,#fff7ed 65%,#f0fdf9 100%)',
      position:'relative', overflowX:'hidden', overflowY:'auto',
    }}>

      {/* ── ORNAMENTAL BACKGROUND ─────────────────────────── */}
      <div style={{ position:'absolute',inset:0,pointerEvents:'none' }}>
        <JaliLight />
        {/* Teal aurora — top left */}
        <div style={{ position:'absolute',width:700,height:600,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(13,148,136,0.09) 0%,transparent 65%)',
          top:-200,left:-150 }}/>
        {/* Purple aurora — top right */}
        <div style={{ position:'absolute',width:500,height:500,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(124,58,237,0.07) 0%,transparent 65%)',
          top:-100,right:-100 }}/>
        {/* Pink aurora — center */}
        <div style={{ position:'absolute',width:400,height:400,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(236,72,153,0.05) 0%,transparent 65%)',
          top:'30%',left:'35%' }}/>
        {/* Warm amber — bottom */}
        <div style={{ position:'absolute',width:500,height:300,borderRadius:'50%',
          background:'radial-gradient(ellipse,rgba(249,115,22,0.06) 0%,transparent 65%)',
          bottom:-80,right:'10%' }}/>
        {/* Bottom ornament line */}
        <div style={{ position:'absolute',bottom:0,left:0,right:0,height:2,
          background:'linear-gradient(90deg,transparent,rgba(13,148,136,0.15),rgba(124,58,237,0.15),rgba(249,115,22,0.15),transparent)' }}/>
      </div>

      {/* ════════════════════════════════════════════════════
          LEFT — Brand Statement
      ═══════════════════════════════════════════════════════ */}
      <div style={{ flex:'0 0 55%',display:'flex',flexDirection:'column',justifyContent:'center',
        padding:'56px 60px',position:'relative',zIndex:1 }}>

        {/* Logo */}
        <div style={{ display:'flex',alignItems:'center',gap:14,marginBottom:44 }}>
          <div style={{
            width:52,height:52,borderRadius:14,
            background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899)',
            padding:3,
            boxShadow:'0 8px 24px rgba(13,148,136,0.3),0 2px 8px rgba(124,58,237,0.2)',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width:'100%',height:'100%',borderRadius:11,display:'block' }} />
          </div>
          <div>
            <div style={{ fontSize:22,fontWeight:900,letterSpacing:'-0.03em',lineHeight:1 }}>
              <span style={{ color:'#0f172a' }}>site</span>
              <span style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>pe</span>
            </div>
            <div style={{ fontSize:9,letterSpacing:'0.2em',color:'rgba(13,148,136,0.7)',fontWeight:700,textTransform:'uppercase',marginTop:2 }}>
              Construction ERP
            </div>
          </div>
        </div>

        {/* Royal badge */}
        <div style={{ display:'inline-flex',alignItems:'center',gap:8,padding:'5px 14px',borderRadius:20,
          background:'linear-gradient(135deg,rgba(13,148,136,0.08),rgba(124,58,237,0.06))',
          border:'1px solid rgba(13,148,136,0.2)',marginBottom:20,width:'fit-content' }}>
          <span style={{ fontSize:12 }}>👑</span>
          <span style={{ fontSize:10,fontWeight:800,
            background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',
            letterSpacing:'0.1em' }}>
            TRUSTED BY 500+ COMPANIES
          </span>
        </div>

        {/* Headline */}
        <h1 style={{ fontSize:52,fontWeight:900,color:'#0f172a',margin:'0 0 16px',lineHeight:1.06,letterSpacing:'-0.03em' }}>
          Build Your<br/>
          <span style={{
            background:'linear-gradient(135deg,#0d9488 0%,#7c3aed 35%,#ec4899 65%,#f97316 100%)',
            WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',
            display:'inline-block',
          }}>
            Construction Empire
          </span>
        </h1>
        <p style={{ fontSize:15,color:'#64748b',margin:'0 0 30px',lineHeight:1.7,maxWidth:420,fontWeight:400 }}>
          The complete construction management platform. Sites, bills, inventory & ledgers — all under one magnificent roof.
        </p>

        {/* Stats */}
        <div style={{ display:'flex',gap:0,marginBottom:30,borderRadius:14,overflow:'hidden',
          border:'1px solid rgba(13,148,136,0.12)',background:'rgba(255,255,255,0.6)',backdropFilter:'blur(8px)' }}>
          {[{n:'500+',l:'Companies'},{n:'50K+',l:'Records'},{n:'100+',l:'Reports'},{n:'99.9%',l:'Uptime'}].map((s,i)=>(
            <div key={i} style={{ flex:1,padding:'13px 0',textAlign:'center',
              borderRight:i<3?'1px solid rgba(13,148,136,0.1)':'none' }}>
              <p style={{ fontSize:19,fontWeight:900,margin:0,letterSpacing:'-0.02em',
                background:`linear-gradient(135deg,${['#0d9488','#7c3aed','#ec4899','#f97316'][i]},${['#14b8a6','#a855f7','#f472b6','#fb923c'][i]})`,
                WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>{s.n}</p>
              <p style={{ fontSize:8,color:'#94a3b8',margin:'3px 0 0',fontWeight:700,letterSpacing:'0.1em',textTransform:'uppercase' }}>{s.l}</p>
            </div>
          ))}
        </div>

        {/* Features */}
        <div style={{ display:'flex',flexDirection:'column',gap:9,marginBottom:36 }}>
          {['Real-time inventory tracking across all sites',
            'Complete bill, challan & payment management',
            '100+ powerful reports & dashboards',
            'Bank-grade security with role-based access'].map((f,i)=>(
            <div key={i} style={{ display:'flex',alignItems:'center',gap:10 }}>
              <div style={{ width:18,height:18,borderRadius:'50%',flexShrink:0,
                background:`linear-gradient(135deg,${['rgba(13,148,136,0.12)','rgba(124,58,237,0.1)','rgba(236,72,153,0.1)','rgba(249,115,22,0.1)'][i]},rgba(255,255,255,0.5))`,
                border:`1px solid ${['rgba(13,148,136,0.3)','rgba(124,58,237,0.25)','rgba(236,72,153,0.25)','rgba(249,115,22,0.25)'][i]}`,
                display:'flex',alignItems:'center',justifyContent:'center' }}>
                <CheckCircle style={{ width:9,height:9,color:['#0d9488','#7c3aed','#ec4899','#f97316'][i] }} />
              </div>
              <span style={{ fontSize:13,color:'#475569',fontWeight:500 }}>{f}</span>
            </div>
          ))}
        </div>

        {/* Left panel bottom line */}
        <div style={{ display:'flex',alignItems:'center',gap:12 }}>
          <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(13,148,136,0.2),rgba(124,58,237,0.1),transparent)' }}/>
          <span style={{ fontSize:10,color:'#94a3b8',fontWeight:600 }}>sitepe.in</span>
        </div>
      </div>

      {/* ════════════════════════════════════════════════════
          RIGHT — Login + CTA cards below
      ═══════════════════════════════════════════════════════ */}
      <div style={{ flex:'0 0 45%',display:'flex',alignItems:'center',justifyContent:'center',
        padding:'40px 52px',position:'relative',zIndex:1 }}>

        {/* Arch behind form */}
        <ArchLight />

        {/* Teal vertical divider */}
        <div style={{ position:'absolute',left:0,top:'10%',height:'80%',width:1,
          background:'linear-gradient(to bottom,transparent,rgba(13,148,136,0.2),rgba(124,58,237,0.15),rgba(13,148,136,0.2),transparent)' }}/>

        <div style={{ width:'100%',maxWidth:380,position:'relative',zIndex:2 }}>

          {/* Form header */}
          <div style={{ marginBottom:22,textAlign:'center' }}>
            <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:8,marginBottom:12 }}>
              <div style={{ height:1,width:28,background:'linear-gradient(to right,transparent,rgba(13,148,136,0.35))' }}/>
              <span style={{ fontSize:13,background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>✦</span>
              <div style={{ height:1,width:28,background:'linear-gradient(to left,transparent,rgba(124,58,237,0.3))' }}/>
            </div>
            <h2 style={{ fontSize:25,fontWeight:900,color:'#0f172a',margin:'0 0 6px',letterSpacing:'-0.02em' }}>
              Welcome Back
            </h2>
            <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>Sign in to your command center</p>
          </div>

          {/* ── LOGIN CARD ── */}
          <div style={{
            background:'rgba(255,255,255,0.75)',
            borderRadius:22, padding:'26px 24px',
            border:'1.5px solid rgba(13,148,136,0.12)',
            boxShadow:'0 4px 6px rgba(0,0,0,0.03),0 20px 48px rgba(13,148,136,0.08),0 8px 24px rgba(124,58,237,0.05),inset 0 1px 0 rgba(255,255,255,0.9)',
            backdropFilter:'blur(20px)',
            marginBottom:14,
          }}>
            {/* Company code */}
            <div style={{ marginBottom:16 }}>
              <Label style={{ fontSize:9,fontWeight:800,color:'rgba(13,148,136,0.7)',letterSpacing:'0.14em',
                textTransform:'uppercase',display:'block',marginBottom:7 }}>Company Code</Label>
              <div style={{ position:'relative' }}>
                <Building2 style={{ position:'absolute',left:12,top:'50%',transform:'translateY(-50%)',
                  width:15,height:15,color:focusedField==='code'?'#0d9488':'#cbd5e1',transition:'color 0.2s' }}/>
                <Input id="companyCode" type="text" placeholder="4-digit code"
                  value={formData.companyCode}
                  onChange={e=>setFormData({...formData,companyCode:e.target.value})}
                  onFocus={()=>setFocusedField('code')} onBlur={()=>setFocusedField(null)}
                  required maxLength={4} data-testid="login-company-code"
                  style={{
                    width:'100%',height:44,paddingLeft:38,fontSize:17,fontWeight:700,letterSpacing:'0.25em',
                    background:'#fff',
                    border:focusedField==='code'?'1.5px solid #0d9488':'1.5px solid #e2e8f0',
                    borderRadius:11,color:'#0f172a',outline:'none',
                    boxShadow:focusedField==='code'?'0 0 0 3px rgba(13,148,136,0.1)':'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Phone */}
            <div style={{ marginBottom:22 }}>
              <Label style={{ fontSize:9,fontWeight:800,color:'rgba(124,58,237,0.7)',letterSpacing:'0.14em',
                textTransform:'uppercase',display:'block',marginBottom:7 }}>Phone Number</Label>
              <div style={{ position:'relative' }}>
                <Phone style={{ position:'absolute',left:12,top:'50%',transform:'translateY(-50%)',
                  width:15,height:15,color:focusedField==='phone'?'#7c3aed':'#cbd5e1',transition:'color 0.2s' }}/>
                <Input id="phone" type="tel" placeholder="Your registered phone"
                  value={formData.phone}
                  onChange={e=>setFormData({...formData,phone:e.target.value})}
                  onFocus={()=>setFocusedField('phone')} onBlur={()=>setFocusedField(null)}
                  required data-testid="login-phone"
                  style={{
                    width:'100%',height:44,paddingLeft:38,fontSize:14,fontWeight:500,
                    background:'#fff',
                    border:focusedField==='phone'?'1.5px solid #7c3aed':'1.5px solid #e2e8f0',
                    borderRadius:11,color:'#0f172a',outline:'none',
                    boxShadow:focusedField==='phone'?'0 0 0 3px rgba(124,58,237,0.1)':'none',
                    transition:'all 0.2s',
                  }}/>
              </div>
            </div>

            {/* Sign In */}
            <button type="button" onClick={handleSubmit} disabled={loading}
              data-testid="login-submit"
              style={{
                width:'100%',height:48,borderRadius:13,border:'none',
                background:loading?'rgba(13,148,136,0.5)':'linear-gradient(135deg,#0d9488 0%,#7c3aed 50%,#ec4899 100%)',
                color:'#fff',fontSize:14,fontWeight:800,
                cursor:loading?'wait':'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',gap:8,
                boxShadow:loading?'none':'0 8px 24px rgba(13,148,136,0.25),0 4px 12px rgba(124,58,237,0.15)',
                transition:'all 0.2s',letterSpacing:'0.01em',
              }}
              onMouseEnter={e=>{if(!loading){e.currentTarget.style.transform='translateY(-1px)';e.currentTarget.style.boxShadow='0 12px 32px rgba(13,148,136,0.3),0 6px 16px rgba(124,58,237,0.2)';}}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 8px 24px rgba(13,148,136,0.25)';}}>
              {loading
                ? <Loader2 style={{ width:16,height:16,animation:'spin 1s linear infinite' }} />
                : <>Sign In <ArrowRight style={{ width:15,height:15 }} /></>
              }
            </button>
          </div>

          {/* ── CTA CARDS — right below login form ── */}
          <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:10 }}>
            <div style={{ height:1,width:16,background:'linear-gradient(to right,transparent,rgba(13,148,136,0.3))' }}/>
            <span style={{ fontSize:9,fontWeight:800,color:'#94a3b8',letterSpacing:'0.14em',textTransform:'uppercase',whiteSpace:'nowrap' }}>New to SitePe?</span>
            <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(13,148,136,0.3),transparent)' }}/>
          </div>

          <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:10 }}>

            {/* Create Company — Pure Gold Bar */}
            <Link to="/signup/company" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:16, padding:'16px 14px',
                background:'linear-gradient(145deg,#7C5800 0%,#C8940A 12%,#FFD700 28%,#FFC200 42%,#FFD700 55%,#E8A800 68%,#C8940A 80%,#A07000 90%,#C8940A 100%)',
                boxShadow:'0 10px 28px rgba(200,148,10,0.45),0 4px 12px rgba(255,215,0,0.3),inset 0 1px 0 rgba(255,245,150,0.6),inset 0 -1px 0 rgba(100,70,0,0.3)',
                cursor:'pointer',transition:'all 0.2s',position:'relative',overflow:'hidden',
                minHeight:140,
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px) scale(1.02)';e.currentTarget.style.boxShadow='0 18px 40px rgba(200,148,10,0.55),0 6px 18px rgba(255,215,0,0.35)';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0) scale(1)';e.currentTarget.style.boxShadow='0 10px 28px rgba(200,148,10,0.45),0 4px 12px rgba(255,215,0,0.3),inset 0 1px 0 rgba(255,245,150,0.6)';}}>

                {/* Gold bar shine streaks */}
                <div style={{ position:'absolute',top:0,left:'8%',width:'18%',height:'100%',
                  background:'linear-gradient(180deg,rgba(255,255,200,0.35),rgba(255,245,100,0.15),transparent)',
                  borderRadius:'0 0 4px 4px',pointerEvents:'none' }}/>
                <div style={{ position:'absolute',top:0,left:'55%',width:'10%',height:'100%',
                  background:'linear-gradient(180deg,rgba(255,255,180,0.2),transparent)',
                  pointerEvents:'none' }}/>

                {/* Chip — gold on gold */}
                <div style={{ position:'absolute',top:12,right:13,
                  width:22,height:17,borderRadius:4,
                  background:'linear-gradient(135deg,#A07000,#FFD700,#8B6000)',
                  border:'1px solid rgba(255,245,100,0.4)',
                  boxShadow:'0 1px 4px rgba(0,0,0,0.25)',
                  display:'flex',flexDirection:'column',justifyContent:'center',gap:2,padding:'3px' }}>
                  <div style={{ height:2,background:'rgba(255,255,150,0.3)',borderRadius:1 }}/>
                  <div style={{ height:2,background:'rgba(255,255,100,0.25)',borderRadius:1,width:'70%' }}/>
                  <div style={{ height:2,background:'rgba(255,255,150,0.3)',borderRadius:1 }}/>
                </div>

                {/* Engraved construction silhouette */}
                <div style={{ position:'absolute',bottom:-4,right:-2,opacity:0.15,fontSize:70,lineHeight:1,
                  filter:'sepia(1)',pointerEvents:'none',userSelect:'none' }}>🏗️</div>

                <div style={{ position:'relative' }}>
                  {/* Hard hat on gold */}
                  <div style={{ width:34,height:34,borderRadius:10,
                    background:'linear-gradient(135deg,rgba(255,255,150,0.25),rgba(255,215,0,0.15))',
                    border:'1px solid rgba(255,245,100,0.35)',
                    display:'flex',alignItems:'center',justifyContent:'center',marginBottom:8,fontSize:18 }}>
                    🪖
                  </div>
                  <p style={{ fontSize:13,fontWeight:900,color:'#3D2800',margin:'0 0 3px',letterSpacing:'-0.01em',
                    textShadow:'0 1px 0 rgba(255,245,100,0.4)' }}>
                    Create Company
                  </p>
                  <p style={{ fontSize:9,color:'rgba(61,40,0,0.6)',margin:'0 0 12px',lineHeight:1.4,fontWeight:600 }}>
                    Launch your empire free
                  </p>
                  <div style={{ display:'inline-flex',alignItems:'center',gap:4,padding:'4px 10px',
                    borderRadius:20,
                    background:'rgba(61,40,0,0.15)',
                    border:'1px solid rgba(61,40,0,0.2)',
                    fontSize:10,fontWeight:800,color:'#3D2800' }}>
                    Get Started <ArrowRight style={{ width:10,height:10 }} />
                  </div>
                </div>
              </div>
            </Link>

            {/* Join Team — light teal glass */}
            <Link to="/signup/employee" style={{ textDecoration:'none' }}>
              <div style={{
                borderRadius:16,padding:'16px 14px',
                background:'rgba(255,255,255,0.7)',
                border:'1.5px solid rgba(13,148,136,0.15)',
                backdropFilter:'blur(16px)',
                boxShadow:'0 6px 20px rgba(13,148,136,0.07),0 2px 8px rgba(124,58,237,0.05)',
                cursor:'pointer',transition:'all 0.2s',
              }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-2px) scale(1.01)';e.currentTarget.style.borderColor='rgba(13,148,136,0.35)';e.currentTarget.style.boxShadow='0 12px 28px rgba(13,148,136,0.12)';}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0) scale(1)';e.currentTarget.style.borderColor='rgba(13,148,136,0.15)';e.currentTarget.style.boxShadow='0 6px 20px rgba(13,148,136,0.07)';}}>
                <div style={{ fontSize:22,marginBottom:7 }}>👷</div>
                <p style={{ fontSize:12,fontWeight:900,color:'#0f172a',margin:'0 0 3px',letterSpacing:'-0.01em' }}>Join Team</p>
                <p style={{ fontSize:9,color:'#94a3b8',margin:'0 0 10px',lineHeight:1.4 }}>Have a code? Join now</p>
                <div style={{ display:'inline-flex',alignItems:'center',gap:4,padding:'4px 10px',
                  borderRadius:20,background:'linear-gradient(135deg,#0d9488,#7c3aed)',
                  fontSize:10,fontWeight:800,color:'#fff' }}>
                  Join Now <ArrowRight style={{ width:10,height:10 }} />
                </div>
              </div>
            </Link>
          </div>

          {/* Bottom trust */}
          <div style={{ display:'flex',justifyContent:'center',gap:18,marginTop:16 }}>
            {[{icon:Shield,l:'Secure',c:'#0d9488'},{icon:Zap,l:'Fast',c:'#7c3aed'},{icon:BarChart3,l:'Powerful',c:'#ec4899'}].map(({icon:Icon,l,c},i)=>(
              <div key={i} style={{ display:'flex',alignItems:'center',gap:4 }}>
                <Icon style={{ width:11,height:11,color:c,opacity:0.5 }} />
                <span style={{ fontSize:9,color:'#94a3b8',fontWeight:600 }}>{l}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: #cbd5e1 !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
