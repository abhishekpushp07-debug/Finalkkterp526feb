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
      background: '#060d18',
      fontFamily: "'Manrope', 'Inter', sans-serif",
    }}>
      {/* ── Left: Form ── */}
      <div style={{
        flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '32px 24px', position: 'relative', overflow: 'hidden',
      }}>
        {/* Teal glow */}
        <div style={{
          position: 'absolute', width: 500, height: 500, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(13,148,136,0.12) 0%, transparent 65%)',
          top: '5%', left: '-15%', pointerEvents: 'none',
        }} />
        <div style={{
          position: 'absolute', width: 400, height: 400, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(6,182,212,0.08) 0%, transparent 65%)',
          bottom: '10%', right: '-10%', pointerEvents: 'none',
        }} />

        <div data-testid="login-card" style={{ width: '100%', maxWidth: 420, position: 'relative', zIndex: 1 }}>
          {/* Logo */}
          <div style={{ textAlign: 'center', marginBottom: 36 }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{
              width: 80, height: 80, margin: '0 auto 14px', borderRadius: 20,
              filter: 'drop-shadow(0 0 30px rgba(13,148,136,0.4))',
            }} />
            <p style={{
              fontSize: 11, color: 'rgba(255,255,255,0.3)', letterSpacing: '0.2em',
              textTransform: 'uppercase', fontWeight: 600,
            }}>Construction ERP</p>
          </div>

          {/* Glass Card */}
          <div style={{
            background: 'linear-gradient(160deg, rgba(13,148,136,0.08), rgba(6,182,212,0.03), rgba(255,255,255,0.02))',
            backdropFilter: 'blur(40px)', border: '1px solid rgba(13,148,136,0.15)',
            borderRadius: 24, padding: '36px 32px',
            boxShadow: '0 0 60px rgba(13,148,136,0.08), 0 32px 64px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.05)',
          }}>
            <h2 style={{ fontSize: 24, fontWeight: 800, color: '#fff', marginBottom: 4 }}>Welcome back</h2>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.4)', marginBottom: 28 }}>Sign in to your company account</p>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              <div>
                <Label htmlFor="companyCode" style={{ fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,0.45)', letterSpacing: '0.08em', textTransform: 'uppercase', display: 'block', marginBottom: 8 }}>Company Code</Label>
                <div style={{ position: 'relative' }}>
                  <Building2 style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'code' ? '#14b8a6' : 'rgba(255,255,255,0.25)', transition: 'color 0.2s' }} />
                  <Input id="companyCode" type="text" placeholder="4-digit code" value={formData.companyCode}
                    onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                    onFocus={() => setFocusedField('code')} onBlur={() => setFocusedField(null)}
                    required maxLength={4} data-testid="login-company-code"
                    style={{
                      width: '100%', height: 50, paddingLeft: 44, fontSize: 17, fontWeight: 700, letterSpacing: '0.25em',
                      background: 'rgba(255,255,255,0.03)',
                      border: focusedField === 'code' ? '1.5px solid rgba(20,184,166,0.5)' : '1.5px solid rgba(255,255,255,0.07)',
                      borderRadius: 14, color: '#fff', outline: 'none',
                      boxShadow: focusedField === 'code' ? '0 0 20px rgba(20,184,166,0.15)' : 'none',
                      transition: 'all 0.2s',
                    }} />
                </div>
              </div>

              <div>
                <Label htmlFor="phone" style={{ fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,0.45)', letterSpacing: '0.08em', textTransform: 'uppercase', display: 'block', marginBottom: 8 }}>Phone Number</Label>
                <div style={{ position: 'relative' }}>
                  <Phone style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'phone' ? '#14b8a6' : 'rgba(255,255,255,0.25)', transition: 'color 0.2s' }} />
                  <Input id="phone" type="tel" placeholder="Your registered phone" value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    onFocus={() => setFocusedField('phone')} onBlur={() => setFocusedField(null)}
                    required data-testid="login-phone"
                    style={{
                      width: '100%', height: 50, paddingLeft: 44, fontSize: 15, fontWeight: 500,
                      background: 'rgba(255,255,255,0.03)',
                      border: focusedField === 'phone' ? '1.5px solid rgba(20,184,166,0.5)' : '1.5px solid rgba(255,255,255,0.07)',
                      borderRadius: 14, color: '#fff', outline: 'none',
                      boxShadow: focusedField === 'phone' ? '0 0 20px rgba(20,184,166,0.15)' : 'none',
                      transition: 'all 0.2s',
                    }} />
                </div>
              </div>

              <Button type="submit" disabled={loading} data-testid="login-submit" style={{
                width: '100%', height: 52, marginTop: 4,
                background: loading ? 'rgba(13,148,136,0.4)' : 'linear-gradient(135deg, #0d9488 0%, #14b8a6 50%, #06b6d4 100%)',
                border: 'none', borderRadius: 14, color: '#fff', fontSize: 15, fontWeight: 700,
                cursor: loading ? 'wait' : 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                boxShadow: '0 0 30px rgba(13,148,136,0.3), 0 8px 20px rgba(0,0,0,0.3)',
                transition: 'all 0.15s',
              }}>
                {loading ? <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} /> : <>Sign In <ArrowRight style={{ width: 18, height: 18 }} /></>}
              </Button>
            </form>
          </div>

          <div style={{ marginTop: 24, textAlign: 'center' }}>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.3)' }}>
              Don't have an account? <Link to="/signup/company" style={{ color: '#14b8a6', fontWeight: 600, textDecoration: 'none' }}>Create Company</Link>
            </p>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.3)', marginTop: 8 }}>
              Employee? <Link to="/signup/employee" style={{ color: '#06b6d4', fontWeight: 600, textDecoration: 'none' }}>Join Company</Link>
            </p>
          </div>
        </div>
      </div>

      {/* ── Right: Brand Panel ── */}
      <div className="hidden lg:flex" style={{
        flex: 1, position: 'relative', overflow: 'hidden',
        background: 'linear-gradient(160deg, #041c2c 0%, #062030 40%, #060d18 100%)',
      }}>
        <div style={{ position: 'absolute', width: 700, height: 700, borderRadius: '50%', background: 'radial-gradient(circle, rgba(13,148,136,0.18) 0%, transparent 55%)', top: '-20%', right: '-15%', animation: 'float 8s ease-in-out infinite' }} />
        <div style={{ position: 'absolute', width: 500, height: 500, borderRadius: '50%', background: 'radial-gradient(circle, rgba(6,182,212,0.1) 0%, transparent 55%)', bottom: '-10%', left: '5%', animation: 'float 10s ease-in-out infinite reverse' }} />
        <div style={{ position: 'absolute', inset: 0, backgroundImage: 'radial-gradient(circle at 1px 1px, rgba(20,184,166,0.05) 1px, transparent 0)', backgroundSize: '48px 48px' }} />

        <div style={{ position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', width: '100%', padding: '48px 60px' }}>
          <img src="/sitepe-logo.png" alt="SitePe" style={{ width: 130, height: 130, borderRadius: 32, marginBottom: 24, filter: 'drop-shadow(0 0 50px rgba(13,148,136,0.4))' }} />
          <h1 style={{ fontSize: 44, fontWeight: 900, color: '#fff', letterSpacing: '-0.02em', marginBottom: 12 }}>
            <span>site</span><span style={{ color: '#14b8a6' }}>pe</span>
          </h1>
          <p style={{ fontSize: 16, color: 'rgba(255,255,255,0.45)', textAlign: 'center', maxWidth: 380, lineHeight: 1.6, marginBottom: 48 }}>
            Construction management simplified.<br/>Sites, bills, inventory — all in one place.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14, width: '100%', maxWidth: 340 }}>
            {[
              { icon: Shield, text: 'Bank-grade security with audit trails', color: '#14b8a6' },
              { icon: Zap, text: 'Real-time inventory & stock tracking', color: '#06b6d4' },
              { icon: BarChart3, text: '100+ reports with advanced filters', color: '#0ea5e9' },
            ].map(({ icon: Icon, text, color }, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'center', gap: 14, padding: '14px 18px',
                background: 'rgba(13,148,136,0.06)', border: '1px solid rgba(13,148,136,0.1)',
                borderRadius: 14, backdropFilter: 'blur(10px)',
              }}>
                <div style={{ width: 36, height: 36, borderRadius: 10, background: `${color}15`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                  <Icon style={{ width: 18, height: 18, color }} />
                </div>
                <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.55)', fontWeight: 500 }}>{text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes float { 0%,100%{transform:translate(0,0)} 33%{transform:translate(15px,-20px)} 66%{transform:translate(-10px,15px)} }
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: rgba(255,255,255,0.18) !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
