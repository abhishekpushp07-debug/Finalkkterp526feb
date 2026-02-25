import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, User, ArrowRight, Loader2, Copy, CheckCircle, Hash, Sparkles } from 'lucide-react';
import { toast } from 'sonner';

/* ── Same jali as login ── */
const JaliLight = () => (
  <svg width="100%" height="100%" xmlns="http://www.w3.org/2000/svg"
    style={{ position:'absolute',inset:0,opacity:0.04 }}>
    <defs>
      <pattern id="jaliS" x="0" y="0" width="60" height="60" patternUnits="userSpaceOnUse">
        <circle cx="30" cy="30" r="12" fill="none" stroke="#0d9488" strokeWidth="0.7"/>
        <circle cx="30" cy="30" r="6" fill="none" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="18" y1="30" x2="42" y2="30" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="30" y1="18" x2="30" y2="42" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="21.5" y1="21.5" x2="38.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <line x1="38.5" y1="21.5" x2="21.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <rect x="0" y="0" width="60" height="60" fill="none" stroke="#0d9488" strokeWidth="0.2" strokeDasharray="4 4"/>
      </pattern>
    </defs>
    <rect width="100%" height="100%" fill="url(#jaliS)"/>
  </svg>
);

const CompanySignupPage = () => {
  const navigate = useNavigate();
  const { signupCompany } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [companyCode, setCompanyCode] = useState('');
  const [copied, setCopied] = useState(false);
  const [focusedField, setFocusedField] = useState(null);
  const [formData, setFormData] = useState({ companyName:'', ownerName:'', phone:'', companyCode:'' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.companyCode || formData.companyCode.length !== 4 || !/^\d{4}$/.test(formData.companyCode)) {
      toast.error('Company code must be exactly 4 digits'); return;
    }
    setLoading(true);
    try {
      const result = await signupCompany(formData.companyName, formData.phone, formData.ownerName, formData.companyCode);
      setCompanyCode(result.company_code);
      setSuccess(true);
      toast.success('Company created successfully!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Signup failed');
    } finally { setLoading(false); }
  };

  const copyCode = () => {
    navigator.clipboard.writeText(companyCode);
    setCopied(true);
    toast.success('Code copied!');
    setTimeout(() => setCopied(false), 2000);
  };

  const BG = 'linear-gradient(150deg,#f0fdfa 0%,#fdf4ff 35%,#fff7ed 65%,#f0fdf9 100%)';

  /* ── Success State ── */
  if (success) {
    return (
      <div style={{ minHeight:'100vh',display:'flex',alignItems:'center',justifyContent:'center',
        background:BG,fontFamily:"'Manrope','Inter',sans-serif",position:'relative',overflow:'hidden',padding:24 }}>
        <JaliLight />
        <div style={{ width:'100%',maxWidth:440,position:'relative',zIndex:1,textAlign:'center' }}>
          <div style={{ width:72,height:72,borderRadius:20,margin:'0 auto 20px',
            background:'linear-gradient(135deg,#0d9488,#7c3aed)',
            display:'flex',alignItems:'center',justifyContent:'center',
            boxShadow:'0 12px 32px rgba(13,148,136,0.3)' }}>
            <CheckCircle style={{ width:36,height:36,color:'#fff' }} />
          </div>
          <h1 style={{ fontSize:28,fontWeight:900,margin:'0 0 8px',
            background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>
            Empire Created! 🏗️
          </h1>
          <p style={{ fontSize:13,color:'#64748b',margin:'0 0 28px' }}>
            Your construction empire is ready. Save your company code.
          </p>
          <div style={{ background:'rgba(255,255,255,0.85)',borderRadius:18,padding:'24px',
            border:'1.5px solid rgba(13,148,136,0.15)',
            boxShadow:'0 8px 32px rgba(13,148,136,0.1)',backdropFilter:'blur(12px)',marginBottom:20 }}>
            <p style={{ fontSize:10,fontWeight:800,color:'rgba(13,148,136,0.7)',
              letterSpacing:'0.14em',textTransform:'uppercase',marginBottom:8 }}>Your Company Code</p>
            <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:12 }}>
              <span style={{ fontSize:42,fontWeight:900,letterSpacing:'0.2em',
                background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>
                {companyCode}
              </span>
              <button onClick={copyCode} style={{ width:38,height:38,borderRadius:10,border:'none',
                background:'linear-gradient(135deg,#0d9488,#7c3aed)',cursor:'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',
                boxShadow:'0 4px 12px rgba(13,148,136,0.3)' }}>
                {copied ? <CheckCircle style={{ width:16,height:16,color:'#fff' }} />
                        : <Copy style={{ width:16,height:16,color:'#fff' }} />}
              </button>
            </div>
            <p style={{ fontSize:10,color:'#94a3b8',marginTop:8 }}>Share this code with your team members</p>
          </div>
          <button onClick={() => navigate('/login')} style={{
            width:'100%',height:48,borderRadius:13,border:'none',
            background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899)',
            color:'#fff',fontSize:14,fontWeight:800,cursor:'pointer',
            boxShadow:'0 8px 24px rgba(13,148,136,0.25)',
            display:'flex',alignItems:'center',justifyContent:'center',gap:8,
          }}>
            Enter Your Empire <ArrowRight style={{ width:15,height:15 }} />
          </button>
        </div>
        <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
      </div>
    );
  }

  const fields = [
    { id:'companyName', icon:Building2, label:'Company Name', placeholder:"e.g. Sharma Constructions", type:'text', key:'companyName', color:'#0d9488' },
    { id:'ownerName',   icon:User,      label:'Owner Name',   placeholder:"Your full name",               type:'text', key:'ownerName',  color:'#7c3aed' },
    { id:'phone',       icon:Phone,     label:'Phone Number', placeholder:"Your phone number",           type:'tel',  key:'phone',      color:'#ec4899' },
    { id:'code',        icon:Hash,      label:'Choose 4-Digit Code', placeholder:"e.g. 1234",            type:'text', key:'companyCode',color:'#f97316', maxLen:4, hint:'This code your team will use to join' },
  ];

  return (
    <div style={{ minHeight:'100vh',display:'flex',fontFamily:"'Manrope','Inter',sans-serif",
      background:BG,position:'relative',overflow:'hidden' }}>
      <JaliLight />

      {/* Aurora blobs */}
      <div style={{ position:'absolute',inset:0,pointerEvents:'none' }}>
        <div style={{ position:'absolute',width:600,height:600,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(13,148,136,0.09) 0%,transparent 65%)',top:-200,left:-150 }}/>
        <div style={{ position:'absolute',width:500,height:500,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(124,58,237,0.07) 0%,transparent 65%)',top:-80,right:-100 }}/>
        <div style={{ position:'absolute',width:400,height:400,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(249,115,22,0.05) 0%,transparent 65%)',bottom:-100,right:'15%' }}/>
      </div>

      {/* Left — Brand */}
      <div style={{ flex:'0 0 44%',display:'flex',flexDirection:'column',justifyContent:'center',
        padding:'56px 52px',position:'relative',zIndex:1 }}>
        <Link to="/login" style={{ textDecoration:'none',display:'flex',alignItems:'center',gap:12,marginBottom:48 }}>
          <div style={{ width:44,height:44,borderRadius:12,
            background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899)',padding:3,
            boxShadow:'0 6px 20px rgba(13,148,136,0.3)' }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width:'100%',height:'100%',borderRadius:9,display:'block' }} />
          </div>
          <div>
            <div style={{ fontSize:18,fontWeight:900,letterSpacing:'-0.02em' }}>
              <span style={{ color:'#0f172a' }}>site</span>
              <span style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>pe</span>
            </div>
            <div style={{ fontSize:8,color:'rgba(13,148,136,0.6)',fontWeight:700,letterSpacing:'0.16em',textTransform:'uppercase' }}>Construction ERP</div>
          </div>
        </Link>

        <div style={{ display:'inline-flex',alignItems:'center',gap:7,padding:'4px 12px',borderRadius:20,
          background:'linear-gradient(135deg,rgba(13,148,136,0.08),rgba(124,58,237,0.06))',
          border:'1px solid rgba(13,148,136,0.2)',marginBottom:16,width:'fit-content' }}>
          <span style={{ fontSize:11 }}>👑</span>
          <span style={{ fontSize:9,fontWeight:800,
            background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',
            letterSpacing:'0.1em' }}>START YOUR EMPIRE FREE</span>
        </div>

        <h1 style={{ fontSize:40,fontWeight:900,color:'#0f172a',margin:'0 0 14px',lineHeight:1.1,letterSpacing:'-0.03em' }}>
          Create Your<br/>
          <span style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899,#f97316)',
            WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>
            Construction Empire
          </span>
        </h1>
        <p style={{ fontSize:14,color:'#64748b',margin:'0 0 32px',lineHeight:1.7,maxWidth:340 }}>
          Set up your company in under 2 minutes. Manage sites, bills, inventory and your entire team from one dashboard.
        </p>

        {/* Steps */}
        {[['1','Fill company details','30 seconds'],
          ['2','Choose your 4-digit code','Your team uses this to join'],
          ['3','Start managing','100+ features ready instantly']].map(([n,t,s],i)=>(
          <div key={i} style={{ display:'flex',alignItems:'flex-start',gap:12,marginBottom:16 }}>
            <div style={{ width:26,height:26,borderRadius:8,flexShrink:0,
              background:`linear-gradient(135deg,${['#0d9488','#7c3aed','#ec4899'][i]},${['#14b8a6','#a855f7','#f472b6'][i]})`,
              display:'flex',alignItems:'center',justifyContent:'center',
              fontSize:11,fontWeight:900,color:'#fff' }}>{n}</div>
            <div>
              <p style={{ fontSize:13,fontWeight:700,color:'#0f172a',margin:0 }}>{t}</p>
              <p style={{ fontSize:10,color:'#94a3b8',margin:0 }}>{s}</p>
            </div>
          </div>
        ))}

        <p style={{ fontSize:12,color:'#94a3b8',marginTop:24 }}>
          Already registered?{' '}
          <Link to="/login" style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',
            WebkitTextFillColor:'transparent',fontWeight:700,textDecoration:'none' }}>
            Sign In →
          </Link>
        </p>
      </div>

      {/* Right — Form */}
      <div style={{ flex:'0 0 56%',display:'flex',alignItems:'center',justifyContent:'center',
        padding:'40px 56px',position:'relative',zIndex:1 }}>
        <div style={{ position:'absolute',left:0,top:'10%',height:'80%',width:1,
          background:'linear-gradient(to bottom,transparent,rgba(13,148,136,0.2),rgba(124,58,237,0.15),transparent)' }}/>
        <div style={{ width:'100%',maxWidth:420 }}>

          <div style={{ marginBottom:24,textAlign:'center' }}>
            <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:8,marginBottom:12 }}>
              <div style={{ height:1,width:28,background:'linear-gradient(to right,transparent,rgba(13,148,136,0.35))' }}/>
              <span style={{ fontSize:13,background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>✦</span>
              <div style={{ height:1,width:28,background:'linear-gradient(to left,transparent,rgba(124,58,237,0.3))' }}/>
            </div>
            <h2 style={{ fontSize:24,fontWeight:900,color:'#0f172a',margin:'0 0 5px',letterSpacing:'-0.02em' }}>
              Launch Your Company
            </h2>
            <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>Free forever for small teams</p>
          </div>

          <div style={{ background:'rgba(255,255,255,0.75)',borderRadius:22,padding:'28px 24px',
            border:'1.5px solid rgba(13,148,136,0.12)',backdropFilter:'blur(20px)',
            boxShadow:'0 4px 6px rgba(0,0,0,0.03),0 20px 48px rgba(13,148,136,0.08)' }}>

            {fields.map(({id,icon:Icon,label,placeholder,type,key,color,maxLen,hint}) => (
              <div key={id} style={{ marginBottom:16 }}>
                <Label style={{ fontSize:9,fontWeight:800,letterSpacing:'0.14em',
                  textTransform:'uppercase',display:'block',marginBottom:7,
                  color:`${color}99` }}>{label}</Label>
                <div style={{ position:'relative' }}>
                  <Icon style={{ position:'absolute',left:12,top:'50%',transform:'translateY(-50%)',
                    width:15,height:15,transition:'color 0.2s',
                    color:focusedField===id ? color : '#cbd5e1' }}/>
                  <Input type={type}
                    placeholder={placeholder}
                    value={formData[key]}
                    onChange={e => setFormData({...formData,[key]:maxLen ? e.target.value.replace(/\D/g,'').slice(0,maxLen) : e.target.value})}
                    onFocus={() => setFocusedField(id)}
                    onBlur={() => setFocusedField(null)}
                    maxLength={maxLen}
                    style={{
                      width:'100%',height:44,paddingLeft:38,fontSize: key==='companyCode' ? 20 : 14,
                      fontWeight: key==='companyCode' ? 700 : 500,
                      letterSpacing: key==='companyCode' ? '0.3em' : 'normal',
                      background:'#fff',
                      border:focusedField===id ? `1.5px solid ${color}` : '1.5px solid #e2e8f0',
                      borderRadius:11,color:'#0f172a',outline:'none',
                      boxShadow:focusedField===id ? `0 0 0 3px ${color}18` : 'none',
                      transition:'all 0.2s',
                    }}/>
                </div>
                {hint && <p style={{ fontSize:9,color:'#94a3b8',margin:'5px 0 0',paddingLeft:2 }}>{hint}</p>}
              </div>
            ))}

            <button type="button" onClick={handleSubmit} disabled={loading}
              style={{
                width:'100%',height:48,borderRadius:13,border:'none',marginTop:8,
                background:loading?'rgba(13,148,136,0.5)':'linear-gradient(135deg,#0d9488 0%,#7c3aed 50%,#ec4899 100%)',
                color:'#fff',fontSize:14,fontWeight:800,cursor:loading?'wait':'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',gap:8,
                boxShadow:loading?'none':'0 8px 24px rgba(13,148,136,0.25)',transition:'all 0.2s',
              }}
              onMouseEnter={e=>{if(!loading){e.currentTarget.style.transform='translateY(-1px)';e.currentTarget.style.boxShadow='0 12px 32px rgba(13,148,136,0.3)';}}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 8px 24px rgba(13,148,136,0.25)';}}>
              {loading ? <Loader2 style={{ width:16,height:16,animation:'spin 1s linear infinite' }} />
                       : <>Create Empire <Sparkles style={{ width:14,height:14 }} /></>}
            </button>
          </div>
        </div>
      </div>

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CompanySignupPage;
