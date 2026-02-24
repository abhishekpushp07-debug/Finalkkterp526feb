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

  const rainbowBorder = focusedField
    ? 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)'
    : 'linear-gradient(135deg, rgba(124,58,237,0.3), rgba(236,72,153,0.3), rgba(249,115,22,0.3), rgba(20,184,166,0.3))';

  return (
    <div data-testid="login-page" style={{
      minHeight: '100vh', display: 'flex',
      background: '#0c0a1a',
      fontFamily: "'Manrope', 'Inter', sans-serif",
      position: 'relative', overflow: 'hidden',
    }}>
      {/* Aurora blobs */}
      <div style={{ position: 'absolute', width: 800, height: 800, borderRadius: '50%', background: 'radial-gradient(circle, rgba(124,58,237,0.15) 0%, transparent 50%)', top: '-30%', left: '-10%', animation: 'aurora1 12s ease-in-out infinite', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', width: 600, height: 600, borderRadius: '50%', background: 'radial-gradient(circle, rgba(236,72,153,0.12) 0%, transparent 50%)', top: '10%', right: '-5%', animation: 'aurora2 15s ease-in-out infinite', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', width: 700, height: 700, borderRadius: '50%', background: 'radial-gradient(circle, rgba(20,184,166,0.1) 0%, transparent 50%)', bottom: '-20%', left: '30%', animation: 'aurora3 18s ease-in-out infinite', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', width: 400, height: 400, borderRadius: '50%', background: 'radial-gradient(circle, rgba(249,115,22,0.08) 0%, transparent 50%)', bottom: '20%', right: '20%', animation: 'aurora1 10s ease-in-out infinite reverse', pointerEvents: 'none' }} />

      {/* ── Left: Form ── */}
      <div style={{
        flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '32px 24px', position: 'relative', zIndex: 1,
      }}>
        <div data-testid="login-card" style={{ width: '100%', maxWidth: 440, position: 'relative' }}>
          {/* Logo */}
          <div style={{ textAlign: 'center', marginBottom: 36 }}>
            <div style={{
              width: 94, height: 94, margin: '0 auto 16px', borderRadius: 24, position: 'relative',
              background: 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
              padding: 3,
            }}>
              <img src="/sitepe-logo.png" alt="SitePe" style={{
                width: '100%', height: '100%', borderRadius: 21,
                display: 'block',
              }} />
            </div>
            <h1 style={{ fontSize: 28, fontWeight: 900, marginBottom: 4 }}>
              <span style={{ color: '#fff' }}>site</span>
              <span style={{
                background: 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316)',
                WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
              }}>pe</span>
            </h1>
            <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.35)', letterSpacing: '0.15em', textTransform: 'uppercase', fontWeight: 600 }}>Construction ERP</p>
          </div>

          {/* Rainbow-bordered card */}
          <div style={{
            borderRadius: 24, padding: 1.5,
            background: rainbowBorder,
            transition: 'all 0.5s',
          }}>
            <div style={{
              background: 'linear-gradient(160deg, rgba(15,12,30,0.97), rgba(12,10,26,0.99))',
              borderRadius: 23, padding: '36px 32px',
              backdropFilter: 'blur(40px)',
            }}>
              <h2 style={{ fontSize: 22, fontWeight: 800, color: '#fff', marginBottom: 4 }}>Welcome back</h2>
              <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.4)', marginBottom: 28 }}>Sign in to your company account</p>

              <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                <div>
                  <Label htmlFor="companyCode" style={{ fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,0.45)', letterSpacing: '0.08em', textTransform: 'uppercase', display: 'block', marginBottom: 8 }}>Company Code</Label>
                  <div style={{ position: 'relative' }}>
                    <Building2 style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'code' ? '#c084fc' : 'rgba(255,255,255,0.25)', transition: 'color 0.3s' }} />
                    <Input id="companyCode" type="text" placeholder="4-digit code" value={formData.companyCode}
                      onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                      onFocus={() => setFocusedField('code')} onBlur={() => setFocusedField(null)}
                      required maxLength={4} data-testid="login-company-code"
                      style={{
                        width: '100%', height: 50, paddingLeft: 44, fontSize: 17, fontWeight: 700, letterSpacing: '0.25em',
                        background: 'rgba(255,255,255,0.04)',
                        border: focusedField === 'code' ? '1.5px solid rgba(192,132,252,0.5)' : '1.5px solid rgba(255,255,255,0.08)',
                        borderRadius: 14, color: '#fff', outline: 'none',
                        boxShadow: focusedField === 'code' ? '0 0 24px rgba(124,58,237,0.2)' : 'none',
                        transition: 'all 0.3s',
                      }} />
                  </div>
                </div>

                <div>
                  <Label htmlFor="phone" style={{ fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,0.45)', letterSpacing: '0.08em', textTransform: 'uppercase', display: 'block', marginBottom: 8 }}>Phone Number</Label>
                  <div style={{ position: 'relative' }}>
                    <Phone style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'phone' ? '#f472b6' : 'rgba(255,255,255,0.25)', transition: 'color 0.3s' }} />
                    <Input id="phone" type="tel" placeholder="Your registered phone" value={formData.phone}
                      onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                      onFocus={() => setFocusedField('phone')} onBlur={() => setFocusedField(null)}
                      required data-testid="login-phone"
                      style={{
                        width: '100%', height: 50, paddingLeft: 44, fontSize: 15, fontWeight: 500,
                        background: 'rgba(255,255,255,0.04)',
                        border: focusedField === 'phone' ? '1.5px solid rgba(244,114,182,0.5)' : '1.5px solid rgba(255,255,255,0.08)',
                        borderRadius: 14, color: '#fff', outline: 'none',
                        boxShadow: focusedField === 'phone' ? '0 0 24px rgba(236,72,153,0.15)' : 'none',
                        transition: 'all 0.3s',
                      }} />
                  </div>
                </div>

                <Button type="submit" disabled={loading} data-testid="login-submit" style={{
                  width: '100%', height: 52, marginTop: 4,
                  background: loading ? 'rgba(124,58,237,0.4)' : 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316)',
                  border: 'none', borderRadius: 14, color: '#fff', fontSize: 15, fontWeight: 700,
                  cursor: loading ? 'wait' : 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                  boxShadow: '0 8px 32px rgba(124,58,237,0.3), 0 4px 16px rgba(236,72,153,0.2)',
                  transition: 'all 0.2s',
                  backgroundSize: '200% 100%',
                  animation: loading ? 'none' : 'shimmer 3s ease-in-out infinite',
                }}>
                  {loading ? <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} /> : <>Sign In <ArrowRight style={{ width: 18, height: 18 }} /></>}
                </Button>
              </form>
            </div>
          </div>

          <div style={{ marginTop: 24, textAlign: 'center' }}>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.3)' }}>
              Don't have an account? <Link to="/signup/company" style={{
                background: 'linear-gradient(135deg, #7c3aed, #ec4899)',
                WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
                fontWeight: 600, textDecoration: 'none',
              }}>Create Company</Link>
            </p>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.3)', marginTop: 8 }}>
              Employee? <Link to="/signup/employee" style={{
                background: 'linear-gradient(135deg, #f97316, #14b8a6)',
                WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
                fontWeight: 600, textDecoration: 'none',
              }}>Join Company</Link>
            </p>
          </div>
        </div>
      </div>

      {/* ── Right: Brand Visual ── */}
      <div className="hidden lg:flex" style={{
        flex: 1, position: 'relative', overflow: 'hidden', zIndex: 1,
      }}>
        {/* Mesh gradient */}
        <div style={{ position: 'absolute', inset: 0, backgroundImage: 'radial-gradient(circle at 1px 1px, rgba(255,255,255,0.02) 1px, transparent 0)', backgroundSize: '32px 32px' }} />

        <div style={{ position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', width: '100%', padding: '48px 60px' }}>
          {/* Large rainbow ring logo */}
          <div style={{
            width: 160, height: 160, borderRadius: 44, position: 'relative',
            background: 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
            padding: 4, marginBottom: 32,
            boxShadow: '0 0 60px rgba(124,58,237,0.3), 0 0 100px rgba(236,72,153,0.15)',
            animation: 'glow 4s ease-in-out infinite alternate',
          }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width: '100%', height: '100%', borderRadius: 40, display: 'block' }} />
          </div>

          <h1 style={{ fontSize: 48, fontWeight: 900, marginBottom: 12, textAlign: 'center' }}>
            <span style={{ color: '#fff' }}>site</span>
            <span style={{
              background: 'linear-gradient(135deg, #7c3aed, #ec4899, #f97316, #14b8a6)',
              WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
            }}>pe</span>
          </h1>
          <p style={{ fontSize: 16, color: 'rgba(255,255,255,0.45)', textAlign: 'center', maxWidth: 380, lineHeight: 1.6, marginBottom: 48 }}>
            Construction management simplified.<br/>Sites, bills, inventory — all in one place.
          </p>

          {/* Feature cards with gradient borders */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12, width: '100%', maxWidth: 360 }}>
            {[
              { icon: Shield, text: 'Bank-grade security', gradient: 'linear-gradient(135deg, #7c3aed, #a855f7)' },
              { icon: Zap, text: 'Real-time inventory tracking', gradient: 'linear-gradient(135deg, #ec4899, #f472b6)' },
              { icon: BarChart3, text: '100+ reports & analytics', gradient: 'linear-gradient(135deg, #f97316, #fb923c)' },
            ].map(({ icon: Icon, text, gradient }, i) => (
              <div key={i} style={{
                borderRadius: 14, padding: 1,
                background: gradient,
              }}>
                <div style={{
                  display: 'flex', alignItems: 'center', gap: 14, padding: '12px 16px',
                  background: 'rgba(12,10,26,0.92)', borderRadius: 13,
                  backdropFilter: 'blur(10px)',
                }}>
                  <Icon style={{ width: 20, height: 20, color: 'rgba(255,255,255,0.7)', flexShrink: 0 }} />
                  <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.6)', fontWeight: 500 }}>{text}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes aurora1 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(40px,-30px) scale(1.1)} }
        @keyframes aurora2 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(-30px,40px) scale(1.05)} }
        @keyframes aurora3 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(20px,-40px) scale(1.08)} }
        @keyframes glow { 0%{box-shadow:0 0 60px rgba(124,58,237,0.3),0 0 100px rgba(236,72,153,0.15)} 100%{box-shadow:0 0 80px rgba(236,72,153,0.3),0 0 120px rgba(124,58,237,0.15)} }
        @keyframes shimmer { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: rgba(255,255,255,0.18) !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
