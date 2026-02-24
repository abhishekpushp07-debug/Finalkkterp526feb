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
      background: '#0a0e1a',
      fontFamily: "'Manrope', 'Inter', sans-serif",
    }}>

      {/* ── Left Panel: Login Form ─────────────────────────────────── */}
      <div style={{
        flex: 1,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '32px 24px',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Subtle background glow */}
        <div style={{
          position: 'absolute',
          width: 500, height: 500,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(13,148,136,0.08) 0%, transparent 70%)',
          top: '10%', left: '-10%',
          pointerEvents: 'none',
        }} />
        <div style={{
          position: 'absolute',
          width: 400, height: 400,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(124,58,237,0.06) 0%, transparent 70%)',
          bottom: '5%', right: '-5%',
          pointerEvents: 'none',
        }} />

        <div data-testid="login-card" style={{
          width: '100%',
          maxWidth: 420,
          position: 'relative',
          zIndex: 1,
        }}>
          {/* Logo */}
          <div style={{ textAlign: 'center', marginBottom: 36 }}>
            <img
              src="/sitepe-logo.png"
              alt="SitePe"
              style={{
                width: 88,
                height: 88,
                margin: '0 auto 16px',
                borderRadius: 20,
                filter: 'drop-shadow(0 8px 24px rgba(124,58,237,0.3))',
              }}
            />
            <p style={{
              fontSize: 13,
              color: 'rgba(255,255,255,0.4)',
              letterSpacing: '0.15em',
              textTransform: 'uppercase',
              fontWeight: 600,
            }}>
              Construction ERP
            </p>
          </div>

          {/* Card */}
          <div style={{
            background: 'linear-gradient(145deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02))',
            backdropFilter: 'blur(40px)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: 24,
            padding: '36px 32px',
            boxShadow: '0 32px 64px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.06)',
          }}>
            <h2 style={{
              fontSize: 22,
              fontWeight: 800,
              color: '#ffffff',
              marginBottom: 4,
            }}>
              Welcome back
            </h2>
            <p style={{
              fontSize: 13,
              color: 'rgba(255,255,255,0.45)',
              marginBottom: 28,
            }}>
              Sign in to your company account
            </p>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              {/* Company Code */}
              <div>
                <Label htmlFor="companyCode" style={{
                  fontSize: 11,
                  fontWeight: 700,
                  color: 'rgba(255,255,255,0.5)',
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                  display: 'block',
                  marginBottom: 8,
                }}>
                  Company Code
                </Label>
                <div style={{ position: 'relative' }}>
                  <Building2 style={{
                    position: 'absolute',
                    left: 14,
                    top: '50%',
                    transform: 'translateY(-50%)',
                    width: 18, height: 18,
                    color: focusedField === 'code' ? '#0d9488' : 'rgba(255,255,255,0.3)',
                    transition: 'color 0.2s',
                  }} />
                  <Input
                    id="companyCode"
                    type="text"
                    placeholder="4-digit code"
                    value={formData.companyCode}
                    onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                    onFocus={() => setFocusedField('code')}
                    onBlur={() => setFocusedField(null)}
                    required
                    maxLength={4}
                    data-testid="login-company-code"
                    style={{
                      width: '100%',
                      height: 50,
                      paddingLeft: 44,
                      fontSize: 17,
                      fontWeight: 700,
                      letterSpacing: '0.25em',
                      background: 'rgba(255,255,255,0.04)',
                      border: focusedField === 'code'
                        ? '1.5px solid rgba(13,148,136,0.6)'
                        : '1.5px solid rgba(255,255,255,0.08)',
                      borderRadius: 14,
                      color: '#ffffff',
                      transition: 'border-color 0.2s, box-shadow 0.2s',
                      boxShadow: focusedField === 'code'
                        ? '0 0 0 3px rgba(13,148,136,0.15), inset 0 1px 0 rgba(255,255,255,0.03)'
                        : 'inset 0 1px 0 rgba(255,255,255,0.03)',
                      outline: 'none',
                    }}
                  />
                </div>
              </div>

              {/* Phone */}
              <div>
                <Label htmlFor="phone" style={{
                  fontSize: 11,
                  fontWeight: 700,
                  color: 'rgba(255,255,255,0.5)',
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                  display: 'block',
                  marginBottom: 8,
                }}>
                  Phone Number
                </Label>
                <div style={{ position: 'relative' }}>
                  <Phone style={{
                    position: 'absolute',
                    left: 14,
                    top: '50%',
                    transform: 'translateY(-50%)',
                    width: 18, height: 18,
                    color: focusedField === 'phone' ? '#0d9488' : 'rgba(255,255,255,0.3)',
                    transition: 'color 0.2s',
                  }} />
                  <Input
                    id="phone"
                    type="tel"
                    placeholder="Your registered phone"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    onFocus={() => setFocusedField('phone')}
                    onBlur={() => setFocusedField(null)}
                    required
                    data-testid="login-phone"
                    style={{
                      width: '100%',
                      height: 50,
                      paddingLeft: 44,
                      fontSize: 15,
                      fontWeight: 500,
                      background: 'rgba(255,255,255,0.04)',
                      border: focusedField === 'phone'
                        ? '1.5px solid rgba(13,148,136,0.6)'
                        : '1.5px solid rgba(255,255,255,0.08)',
                      borderRadius: 14,
                      color: '#ffffff',
                      transition: 'border-color 0.2s, box-shadow 0.2s',
                      boxShadow: focusedField === 'phone'
                        ? '0 0 0 3px rgba(13,148,136,0.15), inset 0 1px 0 rgba(255,255,255,0.03)'
                        : 'inset 0 1px 0 rgba(255,255,255,0.03)',
                      outline: 'none',
                    }}
                  />
                </div>
              </div>

              {/* Submit Button */}
              <Button
                type="submit"
                disabled={loading}
                data-testid="login-submit"
                style={{
                  width: '100%',
                  height: 52,
                  marginTop: 4,
                  background: loading
                    ? 'rgba(13,148,136,0.4)'
                    : 'linear-gradient(135deg, #0d9488, #0f766e)',
                  border: 'none',
                  borderRadius: 14,
                  color: '#ffffff',
                  fontSize: 15,
                  fontWeight: 700,
                  letterSpacing: '0.02em',
                  cursor: loading ? 'wait' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 8,
                  boxShadow: '0 8px 24px rgba(13,148,136,0.35), inset 0 1px 0 rgba(255,255,255,0.15)',
                  transition: 'transform 0.15s, box-shadow 0.15s',
                }}
                onMouseEnter={(e) => { if (!loading) { e.currentTarget.style.transform = 'translateY(-1px)'; e.currentTarget.style.boxShadow = '0 12px 32px rgba(13,148,136,0.45), inset 0 1px 0 rgba(255,255,255,0.15)'; }}}
                onMouseLeave={(e) => { e.currentTarget.style.transform = 'none'; e.currentTarget.style.boxShadow = '0 8px 24px rgba(13,148,136,0.35), inset 0 1px 0 rgba(255,255,255,0.15)'; }}
              >
                {loading ? (
                  <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} />
                ) : (
                  <>Sign In <ArrowRight style={{ width: 18, height: 18 }} /></>
                )}
              </Button>
            </form>
          </div>

          {/* Links */}
          <div style={{ marginTop: 24, textAlign: 'center' }}>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.35)' }}>
              Don't have an account?{' '}
              <Link to="/signup/company" style={{ color: '#0d9488', fontWeight: 600, textDecoration: 'none' }}>
                Create Company
              </Link>
            </p>
            <p style={{ fontSize: 13, color: 'rgba(255,255,255,0.35)', marginTop: 8 }}>
              Employee?{' '}
              <Link to="/signup/employee" style={{ color: '#7c3aed', fontWeight: 600, textDecoration: 'none' }}>
                Join Company
              </Link>
            </p>
          </div>
        </div>
      </div>

      {/* ── Right Panel: Brand Visual (desktop only) ──────────────── */}
      <div className="hidden lg:flex" style={{
        flex: 1,
        position: 'relative',
        overflow: 'hidden',
        background: 'linear-gradient(160deg, #0f172a 0%, #0c1425 40%, #0a0e1a 100%)',
      }}>
        {/* Animated gradient orbs */}
        <div style={{
          position: 'absolute',
          width: 600, height: 600,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(13,148,136,0.15) 0%, transparent 60%)',
          top: '-10%', right: '-10%',
          animation: 'float 8s ease-in-out infinite',
        }} />
        <div style={{
          position: 'absolute',
          width: 500, height: 500,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(124,58,237,0.12) 0%, transparent 60%)',
          bottom: '-5%', left: '10%',
          animation: 'float 10s ease-in-out infinite reverse',
        }} />
        <div style={{
          position: 'absolute',
          width: 300, height: 300,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(234,88,12,0.08) 0%, transparent 60%)',
          top: '40%', left: '30%',
          animation: 'float 12s ease-in-out infinite',
        }} />

        {/* Grid pattern overlay */}
        <div style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `radial-gradient(circle at 1px 1px, rgba(255,255,255,0.03) 1px, transparent 0)`,
          backgroundSize: '40px 40px',
        }} />

        {/* Content */}
        <div style={{
          position: 'relative',
          zIndex: 2,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          width: '100%',
          padding: '48px 60px',
        }}>
          {/* Large logo */}
          <img
            src="/sitepe-logo.png"
            alt="SitePe"
            style={{
              width: 120,
              height: 120,
              borderRadius: 28,
              marginBottom: 24,
              filter: 'drop-shadow(0 16px 40px rgba(124,58,237,0.35))',
            }}
          />

          <h1 style={{
            fontSize: 42,
            fontWeight: 900,
            color: '#ffffff',
            letterSpacing: '-0.02em',
            marginBottom: 12,
            textAlign: 'center',
          }}>
            <span style={{ color: '#ffffff' }}>site</span>
            <span style={{
              background: 'linear-gradient(135deg, #7c3aed, #ec4899)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}>pe</span>
          </h1>

          <p style={{
            fontSize: 16,
            color: 'rgba(255,255,255,0.5)',
            textAlign: 'center',
            maxWidth: 380,
            lineHeight: 1.6,
            marginBottom: 48,
          }}>
            Construction management simplified.<br />
            Sites, bills, inventory — all in one place.
          </p>

          {/* Feature pills */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14, width: '100%', maxWidth: 340 }}>
            {[
              { icon: Shield, text: 'Bank-grade security with audit trails', color: '#0d9488' },
              { icon: Zap, text: 'Real-time inventory & stock tracking', color: '#7c3aed' },
              { icon: BarChart3, text: '100+ reports with advanced filters', color: '#ea580c' },
            ].map(({ icon: Icon, text, color }, i) => (
              <div key={i} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 14,
                padding: '14px 18px',
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.06)',
                borderRadius: 14,
                backdropFilter: 'blur(10px)',
              }}>
                <div style={{
                  width: 36, height: 36,
                  borderRadius: 10,
                  background: `rgba(${color === '#0d9488' ? '13,148,136' : color === '#7c3aed' ? '124,58,237' : '234,88,12'},0.12)`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <Icon style={{ width: 18, height: 18, color }} />
                </div>
                <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.6)', fontWeight: 500 }}>
                  {text}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Keyframe animation */}
      <style>{`
        @keyframes float {
          0%, 100% { transform: translate(0, 0); }
          33% { transform: translate(15px, -20px); }
          66% { transform: translate(-10px, 15px); }
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        input::placeholder {
          color: rgba(255,255,255,0.2) !important;
        }
      `}</style>
    </div>
  );
};

export default LoginPage;
