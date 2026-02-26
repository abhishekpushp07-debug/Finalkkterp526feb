import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Building2, Phone, User, ArrowRight, ArrowLeft, Loader2, Copy, CheckCircle, Hash, Sparkles } from 'lucide-react';
import { toast } from 'sonner';

const CompanySignupPage = () => {
  const navigate = useNavigate();
  const { signupCompany } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [companyCode, setCompanyCode] = useState('');
  const [copied, setCopied] = useState(false);
  const [focusedField, setFocusedField] = useState(null);
  const [formData, setFormData] = useState({ companyName: '', ownerName: '', phone: '', companyCode: '' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.companyName || !formData.ownerName || !formData.phone) {
      toast.error('Please fill all fields');
      return;
    }
    if (!formData.companyCode || formData.companyCode.length !== 4 || !/^\d{4}$/.test(formData.companyCode)) {
      toast.error('Company code must be exactly 4 digits');
      return;
    }
    setLoading(true);
    try {
      const result = await signupCompany(formData.companyName, formData.phone, formData.ownerName, formData.companyCode);
      setCompanyCode(result.company_code);
      setSuccess(true);
      toast.success('Company created successfully!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Signup failed');
    } finally {
      setLoading(false);
    }
  };

  const copyCode = () => {
    navigator.clipboard.writeText(companyCode);
    setCopied(true);
    toast.success('Code copied!');
    setTimeout(() => setCopied(false), 2000);
  };

  // Success State
  if (success) {
    return (
      <div data-testid="signup-success" style={{
        minHeight: '100dvh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '24px 20px',
        fontFamily: "'Manrope', 'Inter', sans-serif",
        background: 'linear-gradient(165deg, #f0fdfa 0%, #ecfdf5 30%, #dcfce7 60%, #f0fdf4 100%)',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Gradient orbs */}
        <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
          <div style={{
            position: 'absolute', width: 300, height: 300, borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(34,197,94,0.2) 0%, transparent 70%)',
            top: -100, right: -80,
          }} />
          <div style={{
            position: 'absolute', width: 250, height: 250, borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(20,184,166,0.15) 0%, transparent 70%)',
            bottom: -50, left: -60,
          }} />
        </div>

        {/* Success Icon */}
        <div style={{
          width: 88, height: 88, borderRadius: 24, marginBottom: 24,
          background: 'linear-gradient(135deg, #22c55e 0%, #10b981 100%)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: '0 16px 48px rgba(34,197,94,0.4)',
          animation: 'bounce 1s ease-in-out',
          position: 'relative', zIndex: 1,
        }}>
          <CheckCircle style={{ width: 44, height: 44, color: '#fff' }} />
        </div>

        <h1 style={{
          fontSize: 26, fontWeight: 900, textAlign: 'center', margin: '0 0 8px',
          color: '#0f172a', position: 'relative', zIndex: 1,
        }}>
          Empire Created! 🏗️
        </h1>
        <p style={{
          fontSize: 13, color: '#64748b', textAlign: 'center', margin: '0 0 28px',
          position: 'relative', zIndex: 1,
        }}>
          Save your company code
        </p>

        {/* Code Card */}
        <div style={{
          width: '100%', maxWidth: 320, background: 'rgba(255,255,255,0.9)',
          borderRadius: 20, padding: '24px', textAlign: 'center',
          border: '1px solid rgba(34,197,94,0.2)',
          boxShadow: '0 8px 32px rgba(34,197,94,0.15)',
          backdropFilter: 'blur(12px)', marginBottom: 20,
          position: 'relative', zIndex: 1,
        }}>
          <p style={{
            fontSize: 10, fontWeight: 800, color: '#22c55e',
            letterSpacing: '0.15em', textTransform: 'uppercase', marginBottom: 12,
          }}>Your Company Code</p>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14 }}>
            <span style={{
              fontSize: 44, fontWeight: 900, letterSpacing: '0.2em',
              background: 'linear-gradient(135deg, #22c55e, #10b981)',
              WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
            }}>
              {companyCode}
            </span>
            <button onClick={copyCode} style={{
              width: 44, height: 44, borderRadius: 12, border: 'none',
              background: 'linear-gradient(135deg, #22c55e, #10b981)',
              cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 4px 16px rgba(34,197,94,0.3)',
            }}>
              {copied ? <CheckCircle style={{ width: 20, height: 20, color: '#fff' }} />
                : <Copy style={{ width: 20, height: 20, color: '#fff' }} />}
            </button>
          </div>
          <p style={{ fontSize: 11, color: '#94a3b8', marginTop: 12 }}>
            Share this code with your team
          </p>
        </div>

        {/* CTA */}
        <button onClick={() => navigate('/login')} style={{
          width: '100%', maxWidth: 320, height: 54, borderRadius: 14, border: 'none',
          background: 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)',
          color: '#fff', fontSize: 15, fontWeight: 800, cursor: 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
          boxShadow: '0 8px 24px rgba(13,148,136,0.35)',
          position: 'relative', zIndex: 1,
        }}>
          Enter Your Empire <ArrowRight style={{ width: 18, height: 18 }} />
        </button>

        <style>{`
          @keyframes bounce {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-10px); }
          }
        `}</style>
      </div>
    );
  }

  return (
    <div data-testid="company-signup-page" style={{
      minHeight: '100dvh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px 20px',
      fontFamily: "'Manrope', 'Inter', sans-serif",
      background: 'linear-gradient(165deg, #fffbeb 0%, #fef3c7 30%, #fde68a 60%, #fef9c3 100%)',
      position: 'relative',
      overflow: 'hidden',
    }}>

      {/* Gradient orbs */}
      <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden' }}>
        <div style={{
          position: 'absolute', width: 300, height: 300, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(251,191,36,0.2) 0%, transparent 70%)',
          top: -100, right: -80, animation: 'float 8s ease-in-out infinite',
        }} />
        <div style={{
          position: 'absolute', width: 250, height: 250, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(245,158,11,0.15) 0%, transparent 70%)',
          bottom: -50, left: -60, animation: 'float 10s ease-in-out infinite reverse',
        }} />
      </div>

      {/* Back Button */}
      <Link to="/login" style={{
        position: 'absolute', top: 20, left: 20,
        width: 40, height: 40, borderRadius: 12,
        background: 'rgba(255,255,255,0.8)', border: '1px solid rgba(251,191,36,0.3)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        textDecoration: 'none', zIndex: 10,
      }}>
        <ArrowLeft style={{ width: 20, height: 20, color: '#92400e' }} />
      </Link>

      {/* Header */}
      <div style={{ textAlign: 'center', marginBottom: 28, position: 'relative', zIndex: 1 }}>
        <div style={{ fontSize: 48, marginBottom: 12 }}>🏗️</div>
        <h1 style={{ fontSize: 26, fontWeight: 900, color: '#78350f', margin: '0 0 6px' }}>
          Create Company
        </h1>
        <p style={{ fontSize: 12, color: '#92400e', margin: 0, opacity: 0.8 }}>
          Start your construction empire
        </p>
      </div>

      {/* Form Card */}
      <div style={{
        width: '100%',
        maxWidth: 340,
        background: 'rgba(255,255,255,0.9)',
        borderRadius: 24,
        padding: '28px 24px',
        border: '1px solid rgba(251,191,36,0.3)',
        boxShadow: '0 8px 32px rgba(251,191,36,0.15)',
        backdropFilter: 'blur(20px)',
        position: 'relative',
        zIndex: 1,
      }}>

        {/* Company Name */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#92400e', display: 'block', marginBottom: 6 }}>
            Company Name
          </label>
          <div style={{ position: 'relative' }}>
            <Building2 style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'name' ? '#f59e0b' : '#d4a574',
              transition: 'color 0.2s',
            }} />
            <Input
              type="text"
              placeholder="e.g. Sharma Constructions"
              value={formData.companyName}
              onChange={e => setFormData({ ...formData, companyName: e.target.value })}
              onFocus={() => setFocusedField('name')}
              onBlur={() => setFocusedField(null)}
              data-testid="company-name"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 15, fontWeight: 500,
                background: focusedField === 'name' ? '#fff' : '#fffbeb',
                border: focusedField === 'name' ? '2px solid #f59e0b' : '2px solid #fde68a',
                borderRadius: 14, color: '#78350f', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Owner Name */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#92400e', display: 'block', marginBottom: 6 }}>
            Owner Name
          </label>
          <div style={{ position: 'relative' }}>
            <User style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'owner' ? '#f59e0b' : '#d4a574',
              transition: 'color 0.2s',
            }} />
            <Input
              type="text"
              placeholder="Your full name"
              value={formData.ownerName}
              onChange={e => setFormData({ ...formData, ownerName: e.target.value })}
              onFocus={() => setFocusedField('owner')}
              onBlur={() => setFocusedField(null)}
              data-testid="owner-name"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 15, fontWeight: 500,
                background: focusedField === 'owner' ? '#fff' : '#fffbeb',
                border: focusedField === 'owner' ? '2px solid #f59e0b' : '2px solid #fde68a',
                borderRadius: 14, color: '#78350f', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Phone */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#92400e', display: 'block', marginBottom: 6 }}>
            Phone Number
          </label>
          <div style={{ position: 'relative' }}>
            <Phone style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'phone' ? '#f59e0b' : '#d4a574',
              transition: 'color 0.2s',
            }} />
            <Input
              type="tel"
              placeholder="Your phone number"
              value={formData.phone}
              onChange={e => setFormData({ ...formData, phone: e.target.value })}
              onFocus={() => setFocusedField('phone')}
              onBlur={() => setFocusedField(null)}
              data-testid="phone"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 15, fontWeight: 500,
                background: focusedField === 'phone' ? '#fff' : '#fffbeb',
                border: focusedField === 'phone' ? '2px solid #f59e0b' : '2px solid #fde68a',
                borderRadius: 14, color: '#78350f', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* 4-Digit Code */}
        <div style={{ marginBottom: 24 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#92400e', display: 'block', marginBottom: 6 }}>
            Choose 4-Digit Code
          </label>
          <div style={{ position: 'relative' }}>
            <Hash style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'code' ? '#f59e0b' : '#d4a574',
              transition: 'color 0.2s',
            }} />
            <Input
              type="text"
              placeholder="e.g. 1234"
              value={formData.companyCode}
              onChange={e => setFormData({ ...formData, companyCode: e.target.value.replace(/\D/g, '').slice(0, 4) })}
              onFocus={() => setFocusedField('code')}
              onBlur={() => setFocusedField(null)}
              maxLength={4}
              data-testid="company-code"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 22, fontWeight: 800,
                letterSpacing: '0.3em', textAlign: 'center',
                background: focusedField === 'code' ? '#fff' : '#fffbeb',
                border: focusedField === 'code' ? '2px solid #f59e0b' : '2px solid #fde68a',
                borderRadius: 14, color: '#78350f', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
          <p style={{ fontSize: 10, color: '#a3a3a3', marginTop: 6, textAlign: 'center' }}>
            Your team will use this code to join
          </p>
        </div>

        {/* Submit */}
        <button
          type="button"
          onClick={handleSubmit}
          disabled={loading}
          data-testid="create-company-submit"
          style={{
            width: '100%', height: 54, borderRadius: 14, border: 'none',
            background: loading
              ? 'rgba(251,191,36,0.5)'
              : 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)',
            color: '#fff', fontSize: 15, fontWeight: 800,
            cursor: loading ? 'wait' : 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
            boxShadow: loading ? 'none' : '0 8px 24px rgba(245,158,11,0.4)',
            transition: 'all 0.2s',
          }}
        >
          {loading ? (
            <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} />
          ) : (
            <>Create Empire <Sparkles style={{ width: 18, height: 18 }} /></>
          )}
        </button>
      </div>

      {/* Footer */}
      <p style={{
        fontSize: 12, color: '#92400e', marginTop: 20, textAlign: 'center',
        position: 'relative', zIndex: 1, opacity: 0.8,
      }}>
        Already have a company?{' '}
        <Link to="/login" style={{ color: '#d97706', fontWeight: 700, textDecoration: 'none' }}>
          Sign In
        </Link>
      </p>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes float { 
          0%, 100% { transform: translateY(0) scale(1); } 
          50% { transform: translateY(-20px) scale(1.05); } 
        }
        input::placeholder { color: #d4a574 !important; }
      `}</style>
    </div>
  );
};

export default CompanySignupPage;
