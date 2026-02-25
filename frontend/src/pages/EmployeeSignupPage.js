import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, User, ArrowRight, Loader2, Clock, CheckCircle, Shield } from 'lucide-react';
import { toast } from 'sonner';

const JaliLight = () => (
  <svg width="100%" height="100%" xmlns="http://www.w3.org/2000/svg"
    style={{ position:'absolute',inset:0,opacity:0.04 }}>
    <defs>
      <pattern id="jaliE" x="0" y="0" width="60" height="60" patternUnits="userSpaceOnUse">
        <circle cx="30" cy="30" r="12" fill="none" stroke="#0d9488" strokeWidth="0.7"/>
        <circle cx="30" cy="30" r="6" fill="none" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="18" y1="30" x2="42" y2="30" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="30" y1="18" x2="30" y2="42" stroke="#0d9488" strokeWidth="0.4"/>
        <line x1="21.5" y1="21.5" x2="38.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <line x1="38.5" y1="21.5" x2="21.5" y2="38.5" stroke="#0d9488" strokeWidth="0.3"/>
        <rect x="0" y="0" width="60" height="60" fill="none" stroke="#0d9488" strokeWidth="0.2" strokeDasharray="4 4"/>
      </pattern>
    </defs>
    <rect width="100%" height="100%" fill="url(#jaliE)"/>
  </svg>
);

const EmployeeSignupPage = () => {
  const navigate = useNavigate();
  const { signupEmployee } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [focusedField, setFocusedField] = useState(null);
  const [formData, setFormData] = useState({ companyCode:'', name:'', phone:'' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await signupEmployee(formData.companyCode, formData.phone, formData.name);
      setSuccess(true);
      toast.success('Registration submitted!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Registration failed');
    } finally { setLoading(false); }
  };

  const BG = 'linear-gradient(150deg,#f0fdfa 0%,#fdf4ff 35%,#fff7ed 65%,#f0fdf9 100%)';

  /* ── Success / Pending State ── */
  if (success) {
    return (
      <div style={{ minHeight:'100vh',display:'flex',alignItems:'center',justifyContent:'center',
        background:BG,fontFamily:"'Manrope','Inter',sans-serif",position:'relative',overflow:'hidden',padding:24 }}>
        <JaliLight />
        <div style={{ width:'100%',maxWidth:420,position:'relative',zIndex:1,textAlign:'center' }}>
          <div style={{ width:72,height:72,borderRadius:20,margin:'0 auto 20px',
            background:'linear-gradient(135deg,#f97316,#7c3aed)',
            display:'flex',alignItems:'center',justifyContent:'center',
            boxShadow:'0 12px 32px rgba(249,115,22,0.25)' }}>
            <Clock style={{ width:36,height:36,color:'#fff' }} />
          </div>
          <h1 style={{ fontSize:28,fontWeight:900,margin:'0 0 8px',
            background:'linear-gradient(135deg,#0d9488,#7c3aed)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>
            Request Submitted! 👷
          </h1>
          <p style={{ fontSize:13,color:'#64748b',margin:'0 0 28px',lineHeight:1.6 }}>
            Your registration is pending approval. Your admin will review and assign your designation soon.
          </p>
          <div style={{ background:'rgba(255,255,255,0.85)',borderRadius:18,padding:'20px',
            border:'1.5px solid rgba(249,115,22,0.15)',marginBottom:20 }}>
            {[
              ['1','Admin reviews your request','Usually within a few hours'],
              ['2','Designation gets assigned','Based on your role'],
              ['3','You receive access','Login with your phone'],
            ].map(([n,t,s],i)=>(
              <div key={i} style={{ display:'flex',alignItems:'flex-start',gap:10,
                marginBottom:i<2?14:0 }}>
                <div style={{ width:22,height:22,borderRadius:6,flexShrink:0,
                  background:`linear-gradient(135deg,${['#0d9488','#7c3aed','#ec4899'][i]},${['#14b8a6','#a855f7','#f472b6'][i]})`,
                  display:'flex',alignItems:'center',justifyContent:'center',fontSize:10,fontWeight:900,color:'#fff' }}>{n}</div>
                <div>
                  <p style={{ fontSize:12,fontWeight:700,color:'#0f172a',margin:0 }}>{t}</p>
                  <p style={{ fontSize:10,color:'#94a3b8',margin:0 }}>{s}</p>
                </div>
              </div>
            ))}
          </div>
          <button onClick={() => navigate('/login')} style={{
            width:'100%',height:48,borderRadius:13,border:'none',
            background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899)',
            color:'#fff',fontSize:14,fontWeight:800,cursor:'pointer',
            boxShadow:'0 8px 24px rgba(13,148,136,0.25)',
            display:'flex',alignItems:'center',justifyContent:'center',gap:8,
          }}>
            Back to Login <ArrowRight style={{ width:15,height:15 }} />
          </button>
        </div>
        <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
      </div>
    );
  }

  const fields = [
    { id:'code', icon:Building2, label:'Company Code', placeholder:'4-digit code from admin', type:'text', key:'companyCode', color:'#0d9488', maxLen:4, hint:'Get this from your company admin' },
    { id:'name', icon:User,      label:'Your Full Name', placeholder:'Enter your name',         type:'text', key:'name',        color:'#7c3aed' },
    { id:'phone',icon:Phone,     label:'Phone Number',   placeholder:'Your phone number',       type:'tel',  key:'phone',       color:'#ec4899' },
  ];

  return (
    <div style={{ minHeight:'100vh',display:'flex',fontFamily:"'Manrope','Inter',sans-serif",
      background:BG,position:'relative',overflow:'hidden' }}>
      <JaliLight />

      {/* Aurora */}
      <div style={{ position:'absolute',inset:0,pointerEvents:'none' }}>
        <div style={{ position:'absolute',width:600,height:600,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(13,148,136,0.09) 0%,transparent 65%)',top:-200,left:-150 }}/>
        <div style={{ position:'absolute',width:500,height:500,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(124,58,237,0.07) 0%,transparent 65%)',top:-80,right:-100 }}/>
        <div style={{ position:'absolute',width:400,height:400,borderRadius:'50%',
          background:'radial-gradient(circle,rgba(236,72,153,0.05) 0%,transparent 65%)',bottom:-100,left:'20%' }}/>
      </div>

      {/* Left */}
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
          background:'linear-gradient(135deg,rgba(13,148,136,0.08),rgba(236,72,153,0.06))',
          border:'1px solid rgba(13,148,136,0.2)',marginBottom:16,width:'fit-content' }}>
          <span style={{ fontSize:11 }}>👷</span>
          <span style={{ fontSize:9,fontWeight:800,
            background:'linear-gradient(135deg,#0d9488,#ec4899)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',
            letterSpacing:'0.1em' }}>JOIN YOUR TEAM</span>
        </div>

        <h1 style={{ fontSize:40,fontWeight:900,color:'#0f172a',margin:'0 0 14px',lineHeight:1.1,letterSpacing:'-0.03em' }}>
          Join Your<br/>
          <span style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899,#f97316)',
            WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>
            Construction Team
          </span>
        </h1>
        <p style={{ fontSize:14,color:'#64748b',margin:'0 0 32px',lineHeight:1.7,maxWidth:340 }}>
          Your company is already on SitePe. Get the 4-digit code from your admin and join in under a minute.
        </p>

        {[['Have company code?','Ask your company owner or admin'],
          ['Submit your details','Name + Phone + Code'],
          ['Wait for approval','Admin assigns your role'],
          ['Start working','Access your dashboard']].map(([t,s],i)=>(
          <div key={i} style={{ display:'flex',alignItems:'flex-start',gap:12,marginBottom:14 }}>
            <div style={{ width:26,height:26,borderRadius:8,flexShrink:0,
              background:`linear-gradient(135deg,${['#0d9488','#7c3aed','#ec4899','#f97316'][i]},${['#14b8a6','#a855f7','#f472b6','#fb923c'][i]})`,
              display:'flex',alignItems:'center',justifyContent:'center',
              fontSize:11,fontWeight:900,color:'#fff' }}>{i+1}</div>
            <div>
              <p style={{ fontSize:13,fontWeight:700,color:'#0f172a',margin:0 }}>{t}</p>
              <p style={{ fontSize:10,color:'#94a3b8',margin:0 }}>{s}</p>
            </div>
          </div>
        ))}

        <div style={{ display:'flex',flexDirection:'column',gap:8,marginTop:24 }}>
          <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>
            Want to create a company?{' '}
            <Link to="/signup/company" style={{ background:'linear-gradient(135deg,#0d9488,#7c3aed)',
              WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',fontWeight:700,textDecoration:'none' }}>
              Create Company →
            </Link>
          </p>
          <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>
            Already registered?{' '}
            <Link to="/login" style={{ background:'linear-gradient(135deg,#7c3aed,#ec4899)',
              WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent',fontWeight:700,textDecoration:'none' }}>
              Sign In →
            </Link>
          </p>
        </div>
      </div>

      {/* Right — Form */}
      <div style={{ flex:'0 0 56%',display:'flex',alignItems:'center',justifyContent:'center',
        padding:'40px 56px',position:'relative',zIndex:1 }}>
        <div style={{ position:'absolute',left:0,top:'10%',height:'80%',width:1,
          background:'linear-gradient(to bottom,transparent,rgba(13,148,136,0.2),rgba(124,58,237,0.15),transparent)' }}/>
        <div style={{ width:'100%',maxWidth:400 }}>

          <div style={{ marginBottom:24,textAlign:'center' }}>
            <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:8,marginBottom:12 }}>
              <div style={{ height:1,width:28,background:'linear-gradient(to right,transparent,rgba(13,148,136,0.35))' }}/>
              <span style={{ fontSize:13,background:'linear-gradient(135deg,#0d9488,#ec4899)',WebkitBackgroundClip:'text',WebkitTextFillColor:'transparent' }}>✦</span>
              <div style={{ height:1,width:28,background:'linear-gradient(to left,transparent,rgba(236,72,153,0.3))' }}/>
            </div>
            <h2 style={{ fontSize:24,fontWeight:900,color:'#0f172a',margin:'0 0 5px',letterSpacing:'-0.02em' }}>
              Join Your Team
            </h2>
            <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>Enter your details below</p>
          </div>

          <div style={{ background:'rgba(255,255,255,0.75)',borderRadius:22,padding:'28px 24px',
            border:'1.5px solid rgba(13,148,136,0.12)',backdropFilter:'blur(20px)',
            boxShadow:'0 4px 6px rgba(0,0,0,0.03),0 20px 48px rgba(13,148,136,0.08)' }}>

            {fields.map(({id,icon:Icon,label,placeholder,type,key,color,maxLen,hint})=>(
              <div key={id} style={{ marginBottom:16 }}>
                <Label style={{ fontSize:9,fontWeight:800,letterSpacing:'0.14em',
                  textTransform:'uppercase',display:'block',marginBottom:7,
                  color:`${color}99` }}>{label}</Label>
                <div style={{ position:'relative' }}>
                  <Icon style={{ position:'absolute',left:12,top:'50%',transform:'translateY(-50%)',
                    width:15,height:15,transition:'color 0.2s',
                    color:focusedField===id ? color : '#cbd5e1' }}/>
                  <Input type={type} placeholder={placeholder}
                    value={formData[key]}
                    onChange={e=>setFormData({...formData,[key]:maxLen?e.target.value.replace(/\D/g,'').slice(0,maxLen):e.target.value})}
                    onFocus={()=>setFocusedField(id)} onBlur={()=>setFocusedField(null)}
                    maxLength={maxLen}
                    style={{
                      width:'100%',height:44,paddingLeft:38,
                      fontSize: key==='companyCode' ? 20 : 14,
                      fontWeight: key==='companyCode' ? 700 : 500,
                      letterSpacing: key==='companyCode' ? '0.3em' : 'normal',
                      background:'#fff',
                      border:focusedField===id?`1.5px solid ${color}`:'1.5px solid #e2e8f0',
                      borderRadius:11,color:'#0f172a',outline:'none',
                      boxShadow:focusedField===id?`0 0 0 3px ${color}18`:'none',
                      transition:'all 0.2s',
                    }}/>
                </div>
                {hint && <p style={{ fontSize:9,color:'#94a3b8',margin:'5px 0 0',paddingLeft:2 }}>{hint}</p>}
              </div>
            ))}

            {/* Security note */}
            <div style={{ display:'flex',alignItems:'center',gap:6,padding:'10px 12px',borderRadius:10,
              background:'rgba(13,148,136,0.05)',border:'1px solid rgba(13,148,136,0.1)',marginBottom:16 }}>
              <Shield style={{ width:12,height:12,color:'#0d9488',flexShrink:0 }} />
              <p style={{ fontSize:10,color:'#64748b',margin:0 }}>Your request goes to admin for approval. You'll get access once assigned.</p>
            </div>

            <button type="button" onClick={handleSubmit} disabled={loading}
              style={{
                width:'100%',height:48,borderRadius:13,border:'none',
                background:loading?'rgba(13,148,136,0.5)':'linear-gradient(135deg,#0d9488 0%,#7c3aed 50%,#ec4899 100%)',
                color:'#fff',fontSize:14,fontWeight:800,cursor:loading?'wait':'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',gap:8,
                boxShadow:loading?'none':'0 8px 24px rgba(13,148,136,0.25)',transition:'all 0.2s',
              }}
              onMouseEnter={e=>{if(!loading){e.currentTarget.style.transform='translateY(-1px)';e.currentTarget.style.boxShadow='0 12px 32px rgba(13,148,136,0.3)';}}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 8px 24px rgba(13,148,136,0.25)';}}>
              {loading ? <Loader2 style={{ width:16,height:16,animation:'spin 1s linear infinite' }} />
                       : <>Submit Request <ArrowRight style={{ width:15,height:15 }} /></>}
            </button>
          </div>
        </div>
      </div>

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default EmployeeSignupPage;
