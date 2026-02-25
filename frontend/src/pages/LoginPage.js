import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2, Shield, Zap, BarChart3 } from 'lucide-react';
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
      toast.success('Login successful!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div data-testid="login-page" style={{
      minHeight: '100vh',
      display: 'flex',
      background: '#f9f7ff',
      fontFamily: "'Manrope', 'Inter', sans-serif",
      position: 'relative',
      overflow: 'hidden',
    }}>

      {/* Soft aurora blobs — very faint on light bg */}
      <div style={{ position:'absolute', width:900, height:900, borderRadius:'50%',
        background:'radial-gradient(circle, rgba(124,58,237,0.07) 0%, transparent 60%)',
        top:'-25%', left:'-15%', pointerEvents:'none' }} />
      <div style={{ position:'absolute', width:700, height:700, borderRadius:'50%',
        background:'radial-gradient(circle, rgba(236,72,153,0.05) 0%, transparent 60%)',
        top:'5%', right:'-10%', pointerEvents:'none' }} />
      <div style={{ position:'absolute', width:600, height:600, borderRadius:'50%',
        background:'radial-gradient(circle, rgba(20,184,166,0.06) 0%, transparent 60%)',
        bottom:'-15%', left:'25%', pointerEvents:'none' }} />

      {/* ── LEFT: Form ── */}
      <div style={{ flex:1, display:'flex', alignItems:'center', justifyContent:'center', padding:'32px 24px', position:'relative', zIndex:1 }}>
        <div data-testid="login-card" style={{ width:'100%', maxWidth:420 }}>

          {/* Logo */}
          <div style={{ textAlign:'center', marginBottom:32 }}>
            <div style={{
              width:80, height:80, margin:'0 auto 14px', borderRadius:22,
              background:'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
              padding:3, boxShadow:'0 12px 40px rgba(124,58,237,0.2)',
            }}>
              <img src="/sitepe-logo.png" alt="SitePe"
                style={{ width:'100%', height:'100%', borderRadius:19, display:'block' }} />
            </div>
            <h1 style={{ fontSize:26, fontWeight:900, margin:'0 0 4px', letterSpacing:'-0.02em' }}>
              <span style={{ color:'#0f172a' }}>site</span>
              <span style={{
                background:'linear-gradient(135deg, #7c3aed, #ec4899, #f97316)',
                WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent',
              }}>pe</span>
            </h1>
            <p style={{ fontSize:11, color:'#94a3b8', letterSpacing:'0.14em', textTransform:'uppercase', fontWeight:600 }}>
              Construction ERP
            </p>
          </div>

          {/* Form card */}
          <div style={{
            background:'rgba(255,255,255,0.85)',
            borderRadius:24,
            padding:'32px 28px',
            boxShadow:'0 4px 6px rgba(0,0,0,0.03), 0 20px 60px rgba(124,58,237,0.08), 0 1px 0 rgba(255,255,255,0.8)',
            border:'1px solid rgba(124,58,237,0.08)',
            backdropFilter:'blur(20px)',
          }}>
            <h2 style={{ fontSize:20, fontWeight:800, color:'#0f172a', marginBottom:4 }}>Welcome back</h2>
            <p style={{ fontSize:13, color:'#94a3b8', marginBottom:26 }}>Sign in to your company account</p>

            <form onSubmit={handleSubmit} style={{ display:'flex', flexDirection:'column', gap:18 }}>

              {/* Company Code */}
              <div>
                <Label htmlFor="companyCode" style={{
                  fontSize:11, fontWeight:700, color:'#64748b', letterSpacing:'0.08em',
                  textTransform:'uppercase', display:'block', marginBottom:7,
                }}>Company Code</Label>
                <div style={{ position:'relative' }}>
                  <Building2 style={{
                    position:'absolute', left:13, top:'50%', transform:'translateY(-50%)',
                    width:17, height:17, transition:'color 0.2s',
                    color: focusedField==='code' ? '#7c3aed' : '#94a3b8',
                  }} />
                  <Input id="companyCode" type="text" placeholder="4-digit code"
                    value={formData.companyCode}
                    onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                    onFocus={() => setFocusedField('code')}
                    onBlur={() => setFocusedField(null)}
                    required maxLength={4} data-testid="login-company-code"
                    style={{
                      width:'100%', height:48, paddingLeft:42, fontSize:17,
                      fontWeight:700, letterSpacing:'0.2em',
                      background:'#fff',
                      border: focusedField==='code'
                        ? '1.5px solid #7c3aed'
                        : '1.5px solid #e2e8f0',
                      borderRadius:12, color:'#0f172a', outline:'none',
                      boxShadow: focusedField==='code' ? '0 0 0 3px rgba(124,58,237,0.1)' : 'none',
                      transition:'all 0.2s',
                    }} />
                </div>
              </div>

              {/* Phone */}
              <div>
                <Label htmlFor="phone" style={{
                  fontSize:11, fontWeight:700, color:'#64748b', letterSpacing:'0.08em',
                  textTransform:'uppercase', display:'block', marginBottom:7,
                }}>Phone Number</Label>
                <div style={{ position:'relative' }}>
                  <Phone style={{
                    position:'absolute', left:13, top:'50%', transform:'translateY(-50%)',
                    width:17, height:17, transition:'color 0.2s',
                    color: focusedField==='phone' ? '#ec4899' : '#94a3b8',
                  }} />
                  <Input id="phone" type="tel" placeholder="Your registered phone"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    onFocus={() => setFocusedField('phone')}
                    onBlur={() => setFocusedField(null)}
                    required data-testid="login-phone"
                    style={{
                      width:'100%', height:48, paddingLeft:42, fontSize:15, fontWeight:500,
                      background:'#fff',
                      border: focusedField==='phone'
                        ? '1.5px solid #ec4899'
                        : '1.5px solid #e2e8f0',
                      borderRadius:12, color:'#0f172a', outline:'none',
                      boxShadow: focusedField==='phone' ? '0 0 0 3px rgba(236,72,153,0.1)' : 'none',
                      transition:'all 0.2s',
                    }} />
                </div>
              </div>

              {/* Sign In button — still vibrant gradient */}
              <Button type="submit" disabled={loading} data-testid="login-submit" style={{
                width:'100%', height:50, marginTop:4,
                background: loading
                  ? '#c4b5fd'
                  : 'linear-gradient(135deg, #7c3aed 0%, #ec4899 50%, #f97316 100%)',
                border:'none', borderRadius:13, color:'#fff', fontSize:14, fontWeight:700,
                cursor: loading ? 'wait' : 'pointer',
                display:'flex', alignItems:'center', justifyContent:'center', gap:8,
                boxShadow: loading ? 'none' : '0 8px 28px rgba(124,58,237,0.25), 0 4px 12px rgba(236,72,153,0.15)',
                transition:'all 0.2s',
                letterSpacing:'0.01em',
              }}>
                {loading
                  ? <Loader2 style={{ width:18, height:18, animation:'spin 1s linear infinite' }} />
                  : <>Sign In <ArrowRight style={{ width:16, height:16 }} /></>
                }
              </Button>
            </form>
          </div>

          {/* Links */}
          <div style={{ marginTop:20 }}>
            {/* ═══ OPTION B: Vibrant side-by-side tall cards ═══ */}
            <div style={{ marginTop:20 }}>
              <div style={{ display:'flex',alignItems:'center',gap:12,marginBottom:14 }}>
                <div style={{ flex:1,height:1,background:'#f1f5f9' }}/>
                <span style={{ fontSize:10,fontWeight:700,color:'#cbd5e1',letterSpacing:'0.12em' }}>NEW HERE?</span>
                <div style={{ flex:1,height:1,background:'#f1f5f9' }}/>
              </div>
              <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:10 }}>

                {/* Create Company — rainbow gradient, big CTA */}
                <Link to="/signup/company" style={{ textDecoration:'none' }}>
                  <div style={{
                    borderRadius:18,padding:'20px 16px 16px',
                    background:'linear-gradient(160deg,#f97316 0%,#ec4899 45%,#8b5cf6 100%)',
                    boxShadow:'0 12px 32px rgba(249,115,22,0.2),0 4px 12px rgba(139,92,246,0.2)',
                    cursor:'pointer',transition:'all 0.2s',textAlign:'center',
                    position:'relative',overflow:'hidden',
                  }}
                  onMouseEnter={e=>{e.currentTarget.style.transform='scale(1.02)';e.currentTarget.style.boxShadow='0 18px 40px rgba(249,115,22,0.3)';}}
                  onMouseLeave={e=>{e.currentTarget.style.transform='scale(1)';e.currentTarget.style.boxShadow='0 12px 32px rgba(249,115,22,0.2),0 4px 12px rgba(139,92,246,0.2)';}}>
                    {/* Grid pattern */}
                    <div style={{ position:'absolute',inset:0,backgroundImage:'linear-gradient(rgba(255,255,255,0.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.05) 1px,transparent 1px)',backgroundSize:'20px 20px' }}/>
                    <div style={{ position:'relative' }}>
                      <div style={{ width:48,height:48,borderRadius:14,background:'rgba(255,255,255,0.2)',backdropFilter:'blur(8px)',display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 10px',fontSize:24 }}>
                        🏗️
                      </div>
                      <p style={{ fontSize:14,fontWeight:900,color:'#fff',margin:'0 0 4px',letterSpacing:'-0.02em' }}>Create Company</p>
                      <p style={{ fontSize:9,color:'rgba(255,255,255,0.8)',margin:'0 0 12px',lineHeight:1.5 }}>
                        Launch your ERP.<br/>Free for small teams.
                      </p>
                      <div style={{ padding:'7px 0',borderRadius:12,background:'rgba(255,255,255,0.25)',backdropFilter:'blur(8px)',fontSize:11,fontWeight:800,color:'#fff',letterSpacing:'0.03em' }}>
                        Start Free ✦
                      </div>
                    </div>
                  </div>
                </Link>

                {/* Join Company — clean glassmorphism */}
                <Link to="/signup/employee" style={{ textDecoration:'none' }}>
                  <div style={{
                    borderRadius:18,padding:'20px 16px 16px',
                    background:'rgba(255,255,255,0.6)',
                    backdropFilter:'blur(12px)',
                    border:'1.5px solid rgba(79,70,229,0.15)',
                    boxShadow:'0 8px 24px rgba(79,70,229,0.08)',
                    cursor:'pointer',transition:'all 0.2s',textAlign:'center',
                  }}
                  onMouseEnter={e=>{e.currentTarget.style.transform='scale(1.02)';e.currentTarget.style.borderColor='rgba(79,70,229,0.35)';e.currentTarget.style.boxShadow='0 12px 32px rgba(79,70,229,0.15)';}}
                  onMouseLeave={e=>{e.currentTarget.style.transform='scale(1)';e.currentTarget.style.borderColor='rgba(79,70,229,0.15)';e.currentTarget.style.boxShadow='0 8px 24px rgba(79,70,229,0.08)';}}>
                    <div style={{ width:48,height:48,borderRadius:14,background:'linear-gradient(135deg,rgba(79,70,229,0.1),rgba(124,58,237,0.1))',display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 10px',fontSize:24 }}>
                      👷
                    </div>
                    <p style={{ fontSize:14,fontWeight:900,color:'#0f172a',margin:'0 0 4px',letterSpacing:'-0.02em' }}>Join Team</p>
                    <p style={{ fontSize:9,color:'#64748b',margin:'0 0 12px',lineHeight:1.5 }}>
                      Have a code?<br/>Join your company.
                    </p>
                    <div style={{ padding:'7px 0',borderRadius:12,background:'linear-gradient(135deg,#4f46e5,#7c3aed)',fontSize:11,fontWeight:800,color:'#fff',letterSpacing:'0.03em' }}>
                      Join Now →
                    </div>
                  </div>
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── RIGHT: Brand panel ── */}
      <div className="hidden lg:flex" style={{
        flex:1, position:'relative', overflow:'hidden', zIndex:1,
        background:'linear-gradient(160deg, #f3eeff 0%, #fce7f3 50%, #ecfdf5 100%)',
        alignItems:'center', justifyContent:'center',
      }}>
        {/* Subtle grid */}
        <div style={{ position:'absolute', inset:0,
          backgroundImage:'radial-gradient(circle at 1px 1px, rgba(124,58,237,0.08) 1px, transparent 0)',
          backgroundSize:'28px 28px' }} />

        <div style={{ position:'relative', zIndex:2, display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', width:'100%', padding:'48px 60px' }}>

          {/* Large logo */}
          <div style={{
            width:140, height:140, borderRadius:38, position:'relative',
            background:'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
            padding:4, marginBottom:28,
            boxShadow:'0 20px 60px rgba(124,58,237,0.2), 0 8px 24px rgba(236,72,153,0.12)',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe"
              style={{ width:'100%', height:'100%', borderRadius:34, display:'block' }} />
          </div>

          <h1 style={{ fontSize:44, fontWeight:900, marginBottom:12, textAlign:'center', letterSpacing:'-0.03em' }}>
            <span style={{ color:'#0f172a' }}>site</span>
            <span style={{
              background:'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
              WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent',
            }}>pe</span>
          </h1>
          <p style={{ fontSize:15, color:'#64748b', textAlign:'center', maxWidth:340, lineHeight:1.65, marginBottom:44 }}>
            Construction management simplified.<br/>
            Sites, bills, inventory — all in one place.
          </p>

          {/* Feature cards — light + colorful left accent */}
          <div style={{ display:'flex', flexDirection:'column', gap:10, width:'100%', maxWidth:340 }}>
            {[
              { icon:Shield,   text:'Bank-grade security',          accent:'#7c3aed', bg:'rgba(124,58,237,0.06)'  },
              { icon:Zap,      text:'Real-time inventory tracking', accent:'#ec4899', bg:'rgba(236,72,153,0.06)'  },
              { icon:BarChart3,text:'100+ reports & analytics',     accent:'#f97316', bg:'rgba(249,115,22,0.06)'  },
            ].map(({ icon:Icon, text, accent, bg }, i) => (
              <div key={i} style={{
                display:'flex', alignItems:'center', gap:13,
                padding:'13px 16px',
                background:'rgba(255,255,255,0.7)',
                borderRadius:14,
                borderLeft:`3px solid ${accent}`,
                backdropFilter:'blur(8px)',
                boxShadow:'0 2px 8px rgba(0,0,0,0.04)',
              }}>
                <div style={{ width:34, height:34, borderRadius:10, background:bg, display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
                  <Icon style={{ width:17, height:17, color:accent }} />
                </div>
                <span style={{ fontSize:13, color:'#1e293b', fontWeight:600 }}>{text}</span>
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
