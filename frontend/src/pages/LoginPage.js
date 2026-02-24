import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2, HardHat, TrendingUp, PieChart } from 'lucide-react';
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
      minHeight: '100vh', display: 'flex',
      background: '#f8fafb',
      fontFamily: "'Manrope', 'Inter', sans-serif",
    }}>
      {/* ── Left: Brand Panel (desktop) ── */}
      <div className="hidden lg:flex" style={{
        flex: '0 0 45%', position: 'relative', overflow: 'hidden',
        background: 'linear-gradient(165deg, #0f766e 0%, #0d9488 40%, #14b8a6 100%)',
      }}>
        {/* Geometric pattern */}
        <div style={{ position: 'absolute', inset: 0, opacity: 0.06, backgroundImage: 'repeating-linear-gradient(45deg, transparent, transparent 40px, #fff 40px, #fff 41px)' }} />
        <div style={{ position: 'absolute', width: 400, height: 400, borderRadius: '50%', background: 'rgba(255,255,255,0.06)', top: '-10%', right: '-5%' }} />
        <div style={{ position: 'absolute', width: 300, height: 300, borderRadius: '50%', background: 'rgba(255,255,255,0.04)', bottom: '5%', left: '-5%' }} />

        <div style={{ position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '60px 56px', width: '100%' }}>
          <img src="/sitepe-logo.png" alt="SitePe" style={{
            width: 72, height: 72, borderRadius: 18, marginBottom: 32,
            boxShadow: '0 12px 40px rgba(0,0,0,0.25)',
          }} />
          <h1 style={{ fontSize: 40, fontWeight: 900, color: '#fff', lineHeight: 1.1, marginBottom: 16 }}>
            Manage your<br/>construction<br/>business.
          </h1>
          <p style={{ fontSize: 15, color: 'rgba(255,255,255,0.75)', maxWidth: 340, lineHeight: 1.6, marginBottom: 48 }}>
            Track sites, bills, payments, inventory and 100+ reports — all from one dashboard.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {[
              { icon: HardHat, label: 'Multi-site management', sub: 'One company, many sites' },
              { icon: TrendingUp, label: 'Real-time financials', sub: 'Profit, cash flow, dues' },
              { icon: PieChart, label: 'Work Programme', sub: 'Stage-wise planning' },
            ].map(({ icon: Icon, label, sub }, i) => (
              <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                <div style={{
                  width: 40, height: 40, borderRadius: 12,
                  background: 'rgba(255,255,255,0.15)', display: 'flex',
                  alignItems: 'center', justifyContent: 'center', flexShrink: 0,
                }}>
                  <Icon style={{ width: 20, height: 20, color: '#fff' }} />
                </div>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: '#fff' }}>{label}</div>
                  <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.6)' }}>{sub}</div>
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 'auto', paddingTop: 48, fontSize: 12, color: 'rgba(255,255,255,0.4)' }}>
            Trusted by construction companies across India
          </div>
        </div>
      </div>

      {/* ── Right: Login Form ── */}
      <div style={{
        flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '32px 24px', position: 'relative',
      }}>
        <div data-testid="login-card" style={{ width: '100%', maxWidth: 400, position: 'relative', zIndex: 1 }}>
          {/* Mobile logo */}
          <div className="lg:hidden" style={{ textAlign: 'center', marginBottom: 32 }}>
            <img src="/sitepe-logo.png" alt="SitePe" style={{ width: 64, height: 64, borderRadius: 16, margin: '0 auto 12px', boxShadow: '0 4px 20px rgba(13,148,136,0.2)' }} />
            <h1 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a' }}>
              site<span style={{ color: '#0d9488' }}>pe</span>
            </h1>
          </div>

          {/* Desktop heading */}
          <div className="hidden lg:block" style={{ marginBottom: 36 }}>
            <h2 style={{ fontSize: 28, fontWeight: 800, color: '#0f172a', marginBottom: 6 }}>Welcome back</h2>
            <p style={{ fontSize: 14, color: '#94a3b8' }}>Enter your company code and phone to continue</p>
          </div>

          {/* Card */}
          <div style={{
            background: '#ffffff',
            borderRadius: 20, padding: '32px 28px',
            boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 8px 32px rgba(0,0,0,0.06)',
            border: '1px solid #e2e8f0',
          }}>
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              <div>
                <Label htmlFor="companyCode" style={{ fontSize: 13, fontWeight: 600, color: '#334155', display: 'block', marginBottom: 6 }}>Company Code</Label>
                <div style={{ position: 'relative' }}>
                  <Building2 style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'code' ? '#0d9488' : '#94a3b8', transition: 'color 0.2s' }} />
                  <Input id="companyCode" type="text" placeholder="4-digit code" value={formData.companyCode}
                    onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                    onFocus={() => setFocusedField('code')} onBlur={() => setFocusedField(null)}
                    required maxLength={4} data-testid="login-company-code"
                    style={{
                      width: '100%', height: 48, paddingLeft: 44, fontSize: 17, fontWeight: 700, letterSpacing: '0.25em',
                      background: '#f8fafc',
                      border: focusedField === 'code' ? '2px solid #0d9488' : '2px solid #e2e8f0',
                      borderRadius: 12, color: '#0f172a', outline: 'none',
                      boxShadow: focusedField === 'code' ? '0 0 0 3px rgba(13,148,136,0.1)' : 'none',
                      transition: 'all 0.15s',
                    }} />
                </div>
              </div>

              <div>
                <Label htmlFor="phone" style={{ fontSize: 13, fontWeight: 600, color: '#334155', display: 'block', marginBottom: 6 }}>Phone Number</Label>
                <div style={{ position: 'relative' }}>
                  <Phone style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 18, height: 18, color: focusedField === 'phone' ? '#0d9488' : '#94a3b8', transition: 'color 0.2s' }} />
                  <Input id="phone" type="tel" placeholder="Your registered phone" value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    onFocus={() => setFocusedField('phone')} onBlur={() => setFocusedField(null)}
                    required data-testid="login-phone"
                    style={{
                      width: '100%', height: 48, paddingLeft: 44, fontSize: 15, fontWeight: 500,
                      background: '#f8fafc',
                      border: focusedField === 'phone' ? '2px solid #0d9488' : '2px solid #e2e8f0',
                      borderRadius: 12, color: '#0f172a', outline: 'none',
                      boxShadow: focusedField === 'phone' ? '0 0 0 3px rgba(13,148,136,0.1)' : 'none',
                      transition: 'all 0.15s',
                    }} />
                </div>
              </div>

              <Button type="submit" disabled={loading} data-testid="login-submit" style={{
                width: '100%', height: 48, marginTop: 4,
                background: loading ? '#94a3b8' : '#0d9488',
                border: 'none', borderRadius: 12, color: '#fff', fontSize: 15, fontWeight: 700,
                cursor: loading ? 'wait' : 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                boxShadow: '0 4px 12px rgba(13,148,136,0.3)',
                transition: 'all 0.15s',
              }}>
                {loading ? <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} /> : <>Sign In <ArrowRight style={{ width: 18, height: 18 }} /></>}
              </Button>
            </form>
          </div>

          <div style={{ marginTop: 24, textAlign: 'center' }}>
            <p style={{ fontSize: 13, color: '#94a3b8' }}>
              Don't have an account? <Link to="/signup/company" style={{ color: '#0d9488', fontWeight: 600, textDecoration: 'none' }}>Create Company</Link>
            </p>
            <p style={{ fontSize: 13, color: '#94a3b8', marginTop: 8 }}>
              Employee? <Link to="/signup/employee" style={{ color: '#7c3aed', fontWeight: 600, textDecoration: 'none' }}>Join Company</Link>
            </p>
          </div>
        </div>
      </div>

      <style>{`
        @keyframes spin { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
        input::placeholder { color: #94a3b8 !important; }
      `}</style>
    </div>
  );
};

export default LoginPage;
