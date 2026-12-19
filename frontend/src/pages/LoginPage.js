import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Phone, Loader2, Sparkles } from 'lucide-react';
import { toast } from 'sonner';
import { AuthError } from '../components/AuthError';
import { CreateCompanyCard } from '../components/auth/CreateCompanyCard';
import { PinField } from '../components/auth/PinField';
import { CreatePinScreen } from '../components/auth/CreatePinScreen';
import { LegalLinks } from '../components/LegalLinks';
import { CompanyIcon, DemoAccounts, GlassField, JoinTeamCard, LoginBrand, SignInButton, TrustRow, Wordmark } from '../components/auth/LoginGlass';
import { authErrorMessage, companyCodeInput } from '../utils/authForm';

const PIN_LABEL = { fontSize: 10, fontWeight: 800, color: 'var(--lgl-label)', letterSpacing: '0.1em', textTransform: 'uppercase', marginBottom: 7 };

const CardHead = ({ mobile }) => (
  <div className="lgl-card__head">
    {mobile ? <><span className="lgl-card__kicker"><Sparkles size={14} /> Welcome Back <Sparkles size={14} /></span><h2>Sign In</h2></>
      : <><h2>Welcome Back</h2><p>Sign in to your command center</p></>}
  </div>
);

const LoginPage = () => {
  const navigate = useNavigate();
  const { login, createPin } = useAuth();
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [formData, setFormData] = useState({ companyCode: '', phone: '' });
  const [pin, setPin] = useState('');
  const [newPinFor, setNewPinFor] = useState(null);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 900);
  const submitRef = useRef(null);

  const pickDemo = (a) => {
    setFormData({ companyCode: companyCodeInput(a.code), phone: a.phone });
    setPin('');
    setErrorMessage('');
    submitRef.current?.focus({ preventScroll: true });
  };

  useEffect(() => {
    const handleResize = () => setIsMobile(window.innerWidth < 900);
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (loading) return;
    setErrorMessage('');
    // A 6 or 10 digit code in the PIN box needs no company code and no phone number.
    const longCode = pin.length === 6 || pin.length === 10;
    if (!longCode && (!formData.companyCode.trim() || !formData.phone.trim())) {
      setErrorMessage('Please enter company code and phone number');
      return;
    }
    setLoading(true);
    try {
      const result = await login(formData.companyCode, formData.phone, pin);
      if (result?.pin_step === 'again') { setPin(''); return; }
      if (result?.pin_step === 'create') { setPin(''); setNewPinFor({ name: result.name || '', owner: Boolean(result.is_owner) }); return; }
      if (result?.pin_step === 'enter') { setErrorMessage('Enter your 4-digit PIN to sign in'); return; }
      toast.success('Welcome back!');
      const userData = result?.user || {};
      navigate(userData.is_ceo ? '/ceo' : '/dashboard');
    } catch (err) {
      setPin('');
      setErrorMessage(authErrorMessage(err, 'Login failed'));
    } finally { setLoading(false); }
  };

  const saveNewPin = async (newPin, confirmPin) => {
    setLoading(true);
    setErrorMessage('');
    try {
      await createPin(formData.companyCode, formData.phone, newPin, confirmPin);
      toast.success('PIN saved. Welcome!');
      navigate('/dashboard');
    } catch (err) {
      setErrorMessage(authErrorMessage(err, 'PIN could not be saved'));
    } finally { setLoading(false); }
  };

  if (newPinFor) {
    return <CreatePinScreen name={newPinFor.name} owner={newPinFor.owner} busy={loading} error={errorMessage} onSubmit={saveNewPin}
      onBack={() => { setNewPinFor(null); setErrorMessage(''); }} />;
  }

  const setCode = v => setFormData({ ...formData, companyCode: companyCodeInput(v) });
  return (
    <div data-testid="login-page" className="app-shell lg-aurora lgl-page">
      <div data-scroll-owner="true" className="scroll-owner lgl-scroll">
        {!isMobile && <LoginBrand />}
        <div className="lgl-col">
          <div className="lgl-inner">
            {isMobile && <Wordmark big />}
            <form onSubmit={handleSubmit} data-testid="login-form" className="lg-pop lgl-card lg-rise">
              <CardHead mobile={isMobile} />
              <GlassField label="Company Code" icon={CompanyIcon} testId="login-company-code" type="text" placeholder="e.g. KK5524" className="lgl-code"
                value={formData.companyCode} onChange={e => setCode(e.target.value)}
                onPaste={e => { e.preventDefault(); setCode(e.clipboardData.getData('text')); }} />
              <GlassField label="Phone Number" icon={Phone} testId="login-phone" type="tel" placeholder="Your registered phone"
                value={formData.phone} onChange={e => setFormData({ ...formData, phone: e.target.value })} />
              <PinField label="4-digit PIN" value={pin} onChange={setPin} testId="login-pin" accent="#0891b2" size={isMobile ? 52 : 46} maxLength={10}
                style={{ marginBottom: 20 }} labelStyle={PIN_LABEL}
                hint="First sign-in after this update? Leave it empty: you will create your PIN on the next screen." />
              <AuthError message={errorMessage} testId="login-error" />
              <SignInButton loading={loading} buttonRef={submitRef} Spinner={Loader2} />
            </form>
            <DemoAccounts formData={formData} onPick={pickDemo} />
            {!isMobile && <div className="lgl-new">New to SitePe?</div>}
            <div className="lgl-cta"><CreateCompanyCard compact={isMobile} /><JoinTeamCard compact={isMobile} /></div>
            <TrustRow />
            <LegalLinks />
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
