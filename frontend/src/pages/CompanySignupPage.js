import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, User, ArrowRight, Loader2, Copy, CheckCircle, Hash } from 'lucide-react';
import { toast } from 'sonner';

const CompanySignupPage = () => {
  const navigate = useNavigate();
  const { signupCompany } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [companyCode, setCompanyCode] = useState('');
  const [copied, setCopied] = useState(false);
  const [formData, setFormData] = useState({ companyName: '', ownerName: '', phone: '', companyCode: '' });

  const handleSubmit = async (e) => {
    e.preventDefault();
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

  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8 bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="w-full max-w-md">
          <div className="glass-card p-8 text-center">
            <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center">
              <CheckCircle className="w-10 h-10 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-800 mb-2">Company Created!</h1>
            <p className="text-slate-500 mb-6">Share this code with your employees to join</p>
            
            <div className="bg-slate-100 rounded-2xl p-6 mb-6">
              <p className="text-sm text-slate-500 mb-2">Your Company Code</p>
              <div className="flex items-center justify-center gap-3">
                <span className="text-5xl font-black text-slate-800 tracking-[0.3em]" data-testid="company-code-display">{companyCode}</span>
                <button onClick={copyCode} className="p-2 hover:bg-slate-200 rounded-lg transition-colors" data-testid="copy-code-btn">
                  {copied ? <CheckCircle className="w-5 h-5 text-emerald-600" /> : <Copy className="w-5 h-5 text-slate-500" />}
                </button>
              </div>
              <p className="text-xs text-slate-400 mt-3">Use this code + your phone number to sign in</p>
            </div>

            <Button onClick={() => navigate('/dashboard')} className="btn-glossy-primary w-full h-12" data-testid="go-dashboard-btn">
              Go to Dashboard <ArrowRight className="w-5 h-5 ml-2" />
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-8 bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
      <div className="w-full max-w-md">
        <div className="glass-card p-8">
          <div className="text-center mb-8">
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-purple-600 to-orange-500 flex items-center justify-center shadow-lg">
              <span className="text-2xl font-black text-white tracking-tight">SP</span>
            </div>
            <h1 className="text-2xl font-bold text-slate-800">Create Company</h1>
            <p className="text-slate-500 mt-2">Register on sitepe</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="companyName">Company Name</Label>
              <div className="relative">
                <Building2 className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input id="companyName" type="text" placeholder="Your company name" className="input-glossy pl-12"
                  value={formData.companyName} onChange={(e) => setFormData({ ...formData, companyName: e.target.value })} required data-testid="signup-company-name" />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="ownerName">Admin / Owner Name</Label>
              <div className="relative">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input id="ownerName" type="text" placeholder="Your name" className="input-glossy pl-12"
                  value={formData.ownerName} onChange={(e) => setFormData({ ...formData, ownerName: e.target.value })} required data-testid="signup-owner-name" />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="companyCode">Choose Company Code (4 digits)</Label>
              <div className="relative">
                <Hash className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input id="companyCode" type="text" placeholder="e.g. 3345" className="input-glossy pl-12 text-xl tracking-[0.3em] font-bold"
                  value={formData.companyCode} onChange={(e) => {
                    const v = e.target.value.replace(/\D/g, '').slice(0, 4);
                    setFormData({ ...formData, companyCode: v });
                  }} required maxLength={4} inputMode="numeric" data-testid="signup-company-code" />
              </div>
              <p className="text-xs text-slate-400">You'll share this code with employees to join your company</p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="phone">Phone Number</Label>
              <div className="relative">
                <Phone className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input id="phone" type="tel" placeholder="Your phone number" className="input-glossy pl-12"
                  value={formData.phone} onChange={(e) => setFormData({ ...formData, phone: e.target.value })} required data-testid="signup-phone" />
              </div>
            </div>

            <div className="bg-sky-50 border border-sky-200 rounded-xl p-4 text-sm text-sky-700">
              Sign in using your company code + phone number. Give the code to employees so they can join.
            </div>

            <Button type="submit" className="btn-glossy-primary w-full h-12 mt-2" disabled={loading} data-testid="signup-submit">
              {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <>Create Company<ArrowRight className="w-5 h-5 ml-2" /></>}
            </Button>
          </form>

          <div className="mt-6 text-center text-sm text-slate-500">
            <p>Already have an account? <Link to="/login" className="text-sky-600 hover:text-sky-700 font-medium">Sign In</Link></p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CompanySignupPage;
