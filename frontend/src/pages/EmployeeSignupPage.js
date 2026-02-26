import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Input } from '../components/ui/input';
import { Building2, Phone, User, ArrowRight, ArrowLeft, Loader2, Clock, CheckCircle } from 'lucide-react';
import { toast } from 'sonner';

const EmployeeSignupPage = () => {
  const navigate = useNavigate();
  const { signupEmployee } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [focusedField, setFocusedField] = useState(null);
  const [formData, setFormData] = useState({ companyCode: '', name: '', phone: '' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.companyCode || !formData.name || !formData.phone) {
      toast.error('Please fill all fields');
      return;
    }
    setLoading(true);
    try {
      await signupEmployee(formData.companyCode, formData.phone, formData.name);
      setSuccess(true);
      toast.success('Registration submitted!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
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
        background: 'linear-gradient(165deg, #faf5ff 0%, #f3e8ff 30%, #e9d5ff 60%, #f5f3ff 100%)',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Gradient orbs */}
        <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
          <div style={{
            position: 'absolute', width: 300, height: 300, borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(139,92,246,0.15) 0%, transparent 70%)',
            top: -100, right: -80,
          }} />
          <div style={{
            position: 'absolute', width: 250, height: 250, borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(168,85,247,0.12) 0%, transparent 70%)',
            bottom: -50, left: -60,
          }} />
        </div>

        {/* Pending Icon */}
        <div style={{
          width: 88, height: 88, borderRadius: 24, marginBottom: 24,
          background: 'linear-gradient(135deg, #8b5cf6 0%, #a855f7 100%)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: '0 16px 48px rgba(139,92,246,0.4)',
          animation: 'pulse 2s ease-in-out infinite',
          position: 'relative', zIndex: 1,
        }}>
          <Clock style={{ width: 44, height: 44, color: '#fff' }} />
        </div>

        <h1 style={{
          fontSize: 24, fontWeight: 900, textAlign: 'center', margin: '0 0 8px',
          color: '#0f172a', position: 'relative', zIndex: 1,
        }}>
          Request Submitted! 👷
        </h1>
        <p style={{
          fontSize: 13, color: '#64748b', textAlign: 'center', margin: '0 0 28px',
          maxWidth: 280, lineHeight: 1.5, position: 'relative', zIndex: 1,
        }}>
          Your admin will review and approve your request soon.
        </p>

        {/* Steps Card */}
        <div style={{
          width: '100%', maxWidth: 320, background: 'rgba(255,255,255,0.9)',
          borderRadius: 20, padding: '20px', textAlign: 'left',
          border: '1px solid rgba(139,92,246,0.2)',
          boxShadow: '0 8px 32px rgba(139,92,246,0.12)',
          backdropFilter: 'blur(12px)', marginBottom: 24,
          position: 'relative', zIndex: 1,
        }}>
          {[
            { num: '1', text: 'Admin reviews request', sub: 'Usually few hours' },
            { num: '2', text: 'Designation assigned', sub: 'Based on your role' },
            { num: '3', text: 'You get access', sub: 'Login with phone' },
          ].map((item, i) => (
            <div key={i} style={{
              display: 'flex', alignItems: 'center', gap: 12,
              marginBottom: i < 2 ? 14 : 0,
            }}>
              <div style={{
                width: 28, height: 28, borderRadius: 8, flexShrink: 0,
                background: `linear-gradient(135deg, ${['#8b5cf6', '#a855f7', '#c084fc'][i]}, ${['#a855f7', '#c084fc', '#d8b4fe'][i]})`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 12, fontWeight: 900, color: '#fff',
              }}>
                {item.num}
              </div>
              <div>
                <p style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', margin: 0 }}>{item.text}</p>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: 0 }}>{item.sub}</p>
              </div>
            </div>
          ))}
        </div>

        {/* CTA */}
        <button onClick={() => navigate('/login')} style={{
          width: '100%', maxWidth: 320, height: 54, borderRadius: 14, border: 'none',
          background: 'linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%)',
          color: '#fff', fontSize: 15, fontWeight: 800, cursor: 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
          boxShadow: '0 8px 24px rgba(139,92,246,0.35)',
          position: 'relative', zIndex: 1,
        }}>
          Back to Login <ArrowRight style={{ width: 18, height: 18 }} />
        </button>

        <style>{`
          @keyframes pulse {
            0%, 100% { box-shadow: 0 16px 48px rgba(139,92,246,0.4); }
            50% { box-shadow: 0 20px 56px rgba(139,92,246,0.5); }
          }
        `}</style>
      </div>
    );
  }

  return (
    <div data-testid="employee-signup-page" style={{
      minHeight: '100dvh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px 20px',
      fontFamily: "'Manrope', 'Inter', sans-serif",
      background: 'linear-gradient(165deg, #f0fdfa 0%, #ecfdf5 30%, #ccfbf1 60%, #f0fdf4 100%)',
      position: 'relative',
      overflow: 'hidden',
    }}>

      {/* Gradient orbs */}
      <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden' }}>
        <div style={{
          position: 'absolute', width: 300, height: 300, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(20,184,166,0.15) 0%, transparent 70%)',
          top: -100, right: -80, animation: 'float 8s ease-in-out infinite',
        }} />
        <div style={{
          position: 'absolute', width: 250, height: 250, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(13,148,136,0.12) 0%, transparent 70%)',
          bottom: -50, left: -60, animation: 'float 10s ease-in-out infinite reverse',
        }} />
      </div>

      {/* Back Button */}
      <Link to="/login" style={{
        position: 'absolute', top: 20, left: 20,
        width: 40, height: 40, borderRadius: 12,
        background: 'rgba(255,255,255,0.8)', border: '1px solid rgba(13,148,136,0.2)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        textDecoration: 'none', zIndex: 10,
      }}>
        <ArrowLeft style={{ width: 20, height: 20, color: '#0d9488' }} />
      </Link>

      {/* Header */}
      <div style={{ textAlign: 'center', marginBottom: 28, position: 'relative', zIndex: 1 }}>
        <div style={{ fontSize: 48, marginBottom: 12 }}>👷</div>
        <h1 style={{ fontSize: 26, fontWeight: 900, color: '#0f172a', margin: '0 0 6px' }}>
          Join Team
        </h1>
        <p style={{ fontSize: 12, color: '#64748b', margin: 0 }}>
          Have an invite code? Join now
        </p>
      </div>

      {/* Form Card */}
      <div style={{
        width: '100%',
        maxWidth: 340,
        background: 'rgba(255,255,255,0.9)',
        borderRadius: 24,
        padding: '28px 24px',
        border: '1px solid rgba(13,148,136,0.15)',
        boxShadow: '0 8px 32px rgba(13,148,136,0.1)',
        backdropFilter: 'blur(20px)',
        position: 'relative',
        zIndex: 1,
      }}>

        {/* Company Code */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#0d9488', display: 'block', marginBottom: 6 }}>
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
              placeholder="Enter 4-digit code"
              value={formData.companyCode}
              onChange={e => setFormData({ ...formData, companyCode: e.target.value })}
              onFocus={() => setFocusedField('code')}
              onBlur={() => setFocusedField(null)}
              maxLength={4}
              data-testid="company-code"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 18, fontWeight: 700,
                letterSpacing: '0.2em', textAlign: 'center',
                background: focusedField === 'code' ? '#fff' : '#f0fdfa',
                border: focusedField === 'code' ? '2px solid #0d9488' : '2px solid #ccfbf1',
                borderRadius: 14, color: '#0f172a', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Name */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6 }}>
            Your Name
          </label>
          <div style={{ position: 'relative' }}>
            <User style={{
              position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
              width: 18, height: 18, color: focusedField === 'name' ? '#7c3aed' : '#94a3b8',
              transition: 'color 0.2s',
            }} />
            <Input
              type="text"
              placeholder="Your full name"
              value={formData.name}
              onChange={e => setFormData({ ...formData, name: e.target.value })}
              onFocus={() => setFocusedField('name')}
              onBlur={() => setFocusedField(null)}
              data-testid="name"
              style={{
                width: '100%', height: 52, paddingLeft: 46, fontSize: 15, fontWeight: 500,
                background: focusedField === 'name' ? '#fff' : '#f8fafc',
                border: focusedField === 'name' ? '2px solid #7c3aed' : '2px solid #e2e8f0',
                borderRadius: 14, color: '#0f172a', outline: 'none', transition: 'all 0.2s',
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
              width: 18, height: 18, color: focusedField === 'phone' ? '#ec4899' : '#94a3b8',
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
                background: focusedField === 'phone' ? '#fff' : '#f8fafc',
                border: focusedField === 'phone' ? '2px solid #ec4899' : '2px solid #e2e8f0',
                borderRadius: 14, color: '#0f172a', outline: 'none', transition: 'all 0.2s',
              }}
            />
          </div>
        </div>

        {/* Submit */}
        <button
          type="button"
          onClick={handleSubmit}
          disabled={loading}
          data-testid="join-team-submit"
          style={{
            width: '100%', height: 54, borderRadius: 14, border: 'none',
            background: loading
              ? 'rgba(13,148,136,0.5)'
              : 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)',
            color: '#fff', fontSize: 15, fontWeight: 800,
            cursor: loading ? 'wait' : 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
            boxShadow: loading ? 'none' : '0 8px 24px rgba(13,148,136,0.35)',
            transition: 'all 0.2s',
          }}
        >
          {loading ? (
            <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} />
          ) : (
            <>Join Team <ArrowRight style={{ width: 18, height: 18 }} /></>
          )}
        </button>
      </div>

      {/* Footer */}
      <p style={{
        fontSize: 12, color: '#64748b', marginTop: 20, textAlign: 'center',
        position: 'relative', zIndex: 1,
      }}>
        Want to create your own company?{' '}
        <Link to="/signup/company" style={{ color: '#0d9488', fontWeight: 700, textDecoration: 'none' }}>
          Create Company
        </Link>
      </p>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes float { 
          0%, 100% { transform: translateY(0) scale(1); } 
          50% { transform: translateY(-20px) scale(1.05); } 
        }
        input::placeholder { color: #94a3b8 !important; }
      `}</style>
    </div>
  );
};

export default EmployeeSignupPage;
