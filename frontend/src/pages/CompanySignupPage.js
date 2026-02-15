import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, Lock, User, ArrowRight, Loader2, Copy, CheckCircle } from 'lucide-react';
import { toast } from 'sonner';

const CompanySignupPage = () => {
  const navigate = useNavigate();
  const { signupCompany } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [companyCode, setCompanyCode] = useState('');
  const [copied, setCopied] = useState(false);
  const [formData, setFormData] = useState({
    companyName: '',
    ownerName: '',
    phone: '',
    password: '',
    confirmPassword: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }
    
    setLoading(true);
    
    try {
      const result = await signupCompany(
        formData.companyName,
        formData.phone,
        formData.password,
        formData.ownerName
      );
      setCompanyCode(result.company_code);
      setSuccess(true);
      toast.success('Company created successfully!');
    } catch (error) {
      const message = error.response?.data?.detail || 'Signup failed';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const copyCode = () => {
    navigator.clipboard.writeText(companyCode);
    setCopied(true);
    toast.success('Code copied to clipboard!');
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
            <p className="text-slate-500 mb-6">Share this code with your employees</p>
            
            <div className="bg-slate-100 rounded-2xl p-6 mb-6">
              <p className="text-sm text-slate-500 mb-2">Your Company Code</p>
              <div className="flex items-center justify-center gap-3">
                <span className="text-4xl font-bold text-slate-800 tracking-wider">{companyCode}</span>
                <button 
                  onClick={copyCode}
                  className="p-2 hover:bg-slate-200 rounded-lg transition-colors"
                  data-testid="copy-code-btn"
                >
                  {copied ? (
                    <CheckCircle className="w-5 h-5 text-emerald-600" />
                  ) : (
                    <Copy className="w-5 h-5 text-slate-500" />
                  )}
                </button>
              </div>
            </div>

            <Button 
              onClick={() => navigate('/dashboard')}
              className="btn-glossy-primary w-full h-12"
              data-testid="go-dashboard-btn"
            >
              Go to Dashboard
              <ArrowRight className="w-5 h-5 ml-2" />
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
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-sky-400 to-sky-600 flex items-center justify-center">
              <Building2 className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-800">Create Company</h1>
            <p className="text-slate-500 mt-2">Register your construction business</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="companyName">Company Name</Label>
              <div className="relative">
                <Building2 className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="companyName"
                  type="text"
                  placeholder="Your company name"
                  className="input-glossy pl-12"
                  value={formData.companyName}
                  onChange={(e) => setFormData({ ...formData, companyName: e.target.value })}
                  required
                  data-testid="signup-company-name"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="ownerName">Your Name</Label>
              <div className="relative">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="ownerName"
                  type="text"
                  placeholder="Owner/Admin name"
                  className="input-glossy pl-12"
                  value={formData.ownerName}
                  onChange={(e) => setFormData({ ...formData, ownerName: e.target.value })}
                  required
                  data-testid="signup-owner-name"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="phone">Phone Number</Label>
              <div className="relative">
                <Phone className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="phone"
                  type="tel"
                  placeholder="Your phone number"
                  className="input-glossy pl-12"
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  required
                  data-testid="signup-phone"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="password"
                  type="password"
                  placeholder="Create password"
                  className="input-glossy pl-12"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  required
                  minLength={6}
                  data-testid="signup-password"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="confirmPassword">Confirm Password</Label>
              <div className="relative">
                <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="confirmPassword"
                  type="password"
                  placeholder="Confirm password"
                  className="input-glossy pl-12"
                  value={formData.confirmPassword}
                  onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                  required
                  data-testid="signup-confirm-password"
                />
              </div>
            </div>

            <Button 
              type="submit" 
              className="btn-glossy-primary w-full h-12 mt-6"
              disabled={loading}
              data-testid="signup-submit"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <>
                  Create Company
                  <ArrowRight className="w-5 h-5 ml-2" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 text-center text-sm text-slate-500">
            <p>
              Already have an account?{' '}
              <Link to="/login" className="text-sky-600 hover:text-sky-700 font-medium">
                Sign In
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CompanySignupPage;
