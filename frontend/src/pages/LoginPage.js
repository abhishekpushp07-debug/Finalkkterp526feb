import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Building2, Phone, ArrowRight, Loader2, Sparkles } from 'lucide-react';
import { toast } from 'sonner';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({ companyCode: '', phone: '' });
  const [focusedField, setFocusedField] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.companyCode || !formData.phone) {
      toast.error('Please fill all fields');
      return;
    }
    setLoading(true);
    try {
      const result = await login(formData.companyCode, formData.phone);
      toast.success('Welcome back!');
      const userData = result?.user || {};
      navigate(userData.is_ceo ? '/ceo' : '/dashboard');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div data-testid="login-page" style={{
      minHeight: '100dvh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px 20px',
      fontFamily: "'Manrope', 'Inter', sans-serif",
      background: 'linear-gradient(165deg, #f0fdfa 0%, #ecfdf5 30%, #f0fdf4 60%, #faf5ff 100%)',
      position: 'relative',
      overflow: 'hidden',
    }}>
      
      {/* Animated gradient orbs */}
      <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden' }}>
        <div style={{
          position: 'absolute', width: 300, height: 300, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(20,184,166,0.15) 0%, transparent 70%)',
          top: -100, right: -80, animation: 'float 8s ease-in-out infinite',
        }} />
        <div style={{
          position: 'absolute', width: 250, height: 250, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(139,92,246,0.12) 0%, transparent 70%)',
          bottom: -50, left: -60, animation: 'float 10s ease-in-out infinite reverse',
        }} />
        <div style={{
          position: 'absolute', width: 150, height: 150, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(236,72,153,0.08) 0%, transparent 70%)',
          top: '40%', left: '10%', animation: 'float 12s ease-in-out infinite',
        }} />
      </div>

      {/* Logo + Brand */}
      <div style={{ textAlign: 'center', marginBottom: 32, position: 'relative', zIndex: 1 }}>
        <div style={{
          width: 72, height: 72, borderRadius: 20, margin: '0 auto 16px',
          background: 'linear-gradient(135deg, #0d9488 0%, #7c3aed 50%, #ec4899 100%)',
          padding: 4,
          boxShadow: '0 12px 40px rgba(13,148,136,0.3), 0 4px 16px rgba(124,58,237,0.2)',
          animation: 'pulse 3s ease-in-out infinite',
        }}>
          <div style={{
            width: '100%', height: '100%', borderRadius: 16,
            background: '#fff',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width: 48, height: 48, borderRadius: 12 }} 
              onError={(e) => { e.target.style.display = 'none'; e.target.nextSibling.style.display = 'flex'; }}
            />
            <div style={{ display: 'none', alignItems: 'center', justifyContent: 'center', width: 48, height: 48 }}>
              <Building2 style={{ width: 28, height: 28, color: '#0d9488' }} />
            </div>
          </div>
        </div>
        
        <h1 style={{ fontSize: 28, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: '-0.02em' }}>
          <span>site</span>
          <span style={{ background: 'linear-gradient(135deg, #0d9488, #7c3aed)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>pe</span>
        </h1>
        <p style={{ fontSize: 12, color: '#64748b', margin: 0, fontWeight: 500 }}>Construction ERP</p>
      </div>

      {/* Login Card */}
      <div style={{
        width: '100%',
        maxWidth: 340,
        background: 'rgba(255,255,255,0.85)',
        borderRadius: 24,
        padding: '28px 24px',
        border: '1px solid rgba(255,255,255,0.8)',
        boxShadow: '0 8px 32px rgba(13,148,136,0.1), 0 2px 8px rgba(0,0,0,0.04)',
        backdropFilter: 'blur(20px)',
        position: 'relative',
        zIndex: 1,
      }}>
        
        {/* Card Header */}
        <div style={{ textAlign: 'center', marginBottom: 24 }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
            <Sparkles style={{ width: 14, height: 14, color: '#0d9488' }} />
            <span style={{ fontSize: 10, fontWeight: 800, color: '#0d9488', letterSpacing: '0.15em', textTransform: 'uppercase' }}>Welcome Back</span>
            <Sparkles style={{ width: 14, height: 14, color: '#7c3aed' }} />
          </div>
          <h2 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', margin: 0 }}>Sign In</h2>
        </div>

        {/* Company Code */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6 }}>
            Company Code
          </label>
          <div style={{ position: 'relative' }}>
            <Building2 style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'code' ? '#0d9488' : '#94a3b8',
              transition: 'color 0.2s',
            }} />
            <Input
              type="text"
              placeholder="Enter code"
              value={formData.companyCode}
              onChange={e => setFormData({ ...formData, companyCode: e.target.value })}
              onFocus={() => setFocusedField('code')}
              onBlur={() => setFocusedField(null)}
              data-testid="login-company-code"
              style={{
                width: '100%',
                height: 52,
                paddingLeft: 46,
                fontSize: 16,
                fontWeight: 700,
                letterSpacing: '0.15em',
                background: focusedField === 'code' ? '#fff' : '#f8fafc',
                border: focusedField === 'code' ? '2px solid #0d9488' : '2px solid #e2e8f0',
                borderRadius: 14,
                color: '#0f172a',
                outline: 'none',
                transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Phone */}
        <div style={{ marginBottom: 24 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6 }}>
            Phone Number
          </label>
          <div style={{ position: 'relative' }}>
            <Phone style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'phone' ? '#7c3aed' : '#94a3b8',
              transition: 'color 0.2s',
            }} />
            <Input
              type="tel"
              placeholder="Your registered phone"
              value={formData.phone}
              onChange={e => setFormData({ ...formData, phone: e.target.value })}
              onFocus={() => setFocusedField('phone')}
              onBlur={() => setFocusedField(null)}
              data-testid="login-phone"
              style={{
                width: '100%',
                height: 52,
                paddingLeft: 46,
                fontSize: 15,
                fontWeight: 500,
                background: focusedField === 'phone' ? '#fff' : '#f8fafc',
                border: focusedField === 'phone' ? '2px solid #7c3aed' : '2px solid #e2e8f0',
                borderRadius: 14,
                color: '#0f172a',
                outline: 'none',
                transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="button"
          onClick={handleSubmit}
          disabled={loading}
          data-testid="login-submit"
          style={{
            width: '100%',
            height: 54,
            borderRadius: 14,
            border: 'none',
            background: loading 
              ? 'rgba(13,148,136,0.5)' 
              : 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)',
            color: '#fff',
            fontSize: 15,
            fontWeight: 800,
            cursor: loading ? 'wait' : 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 8,
            boxShadow: loading ? 'none' : '0 8px 24px rgba(13,148,136,0.35)',
            transition: 'all 0.2s',
            transform: 'translateZ(0)',
          }}
        >
          {loading ? (
            <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} />
          ) : (
            <>Sign In <ArrowRight style={{ width: 18, height: 18 }} /></>
          )}
        </button>
      </div>

      {/* CTA Cards */}
      <div style={{
        width: '100%',
        maxWidth: 340,
        marginTop: 20,
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        gap: 12,
        position: 'relative',
        zIndex: 1,
      }}>
        
        {/* Create Company */}
        <Link to="/signup/company" style={{ textDecoration: 'none' }}>
          <div style={{
            borderRadius: 18,
            padding: '18px 16px',
            background: 'linear-gradient(145deg, #fef3c7 0%, #fde68a 50%, #fcd34d 100%)',
            border: '1px solid rgba(251,191,36,0.3)',
            boxShadow: '0 6px 20px rgba(251,191,36,0.25)',
            transition: 'all 0.2s',
            textAlign: 'center',
          }}>
            <div style={{ fontSize: 28, marginBottom: 8 }}>🏗️</div>
            <p style={{ fontSize: 13, fontWeight: 800, color: '#78350f', margin: '0 0 4px' }}>Create Company</p>
            <p style={{ fontSize: 10, color: '#92400e', margin: 0, opacity: 0.8 }}>Start free today</p>
          </div>
        </Link>

        {/* Join Team */}
        <Link to="/signup/employee" style={{ textDecoration: 'none' }}>
          <div style={{
            borderRadius: 18,
            padding: '18px 16px',
            background: 'rgba(255,255,255,0.8)',
            border: '1px solid rgba(13,148,136,0.15)',
            boxShadow: '0 4px 16px rgba(13,148,136,0.08)',
            backdropFilter: 'blur(10px)',
            transition: 'all 0.2s',
            textAlign: 'center',
          }}>
            <div style={{ fontSize: 28, marginBottom: 8 }}>👷</div>
            <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: '0 0 4px' }}>Join Team</p>
            <p style={{ fontSize: 10, color: '#64748b', margin: 0 }}>Have an invite?</p>
          </div>
        </Link>
      </div>

      {/* Footer Trust */}
      <div style={{
        marginTop: 24,
        display: 'flex',
        alignItems: 'center',
        gap: 16,
        position: 'relative',
        zIndex: 1,
      }}>
        {['🔒 Secure', '⚡ Fast', '📊 Powerful'].map((item, i) => (
          <span key={i} style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600 }}>{item}</span>
        ))}
      </div>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes float { 
          0%, 100% { transform: translateY(0) scale(1); } 
          50% { transform: translateY(-20px) scale(1.05); } 
        }
        @keyframes pulse {
          0%, 100% { box-shadow: 0 12px 40px rgba(13,148,136,0.3), 0 4px 16px rgba(124,58,237,0.2); }
          50% { box-shadow: 0 16px 48px rgba(13,148,136,0.4), 0 6px 20px rgba(124,58,237,0.25); }
        }
        input::placeholder { color: #94a3b8 !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
