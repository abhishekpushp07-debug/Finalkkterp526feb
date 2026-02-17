import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, ArrowRight, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({ companyCode: '', phone: '' });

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
    <div className="min-h-screen flex">
      <div className="flex-1 flex items-center justify-center p-8 bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="w-full max-w-md">
          <div className="glass-card p-8">
            <div className="text-center mb-8">
              <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-purple-600 to-orange-500 flex items-center justify-center shadow-lg">
                <span className="text-2xl font-black text-white tracking-tight">SP</span>
              </div>
              <h1 className="text-2xl font-bold text-slate-800">sitepe</h1>
              <p className="text-slate-500 mt-2">Sign in to your company account</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="companyCode">Company Code</Label>
                <div className="relative">
                  <Building2 className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <Input
                    id="companyCode"
                    type="text"
                    placeholder="4-digit code"
                    className="input-glossy pl-12 text-lg tracking-widest font-bold"
                    value={formData.companyCode}
                    onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                    required
                    maxLength={4}
                    data-testid="login-company-code"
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
                    placeholder="Your registered phone"
                    className="input-glossy pl-12"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    required
                    data-testid="login-phone"
                  />
                </div>
              </div>

              <Button type="submit" className="btn-glossy-primary w-full h-12" disabled={loading} data-testid="login-submit">
                {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <>Sign In<ArrowRight className="w-5 h-5 ml-2" /></>}
              </Button>
            </form>

            <div className="mt-6 text-center text-sm text-slate-500">
              <p>Don't have an account? <Link to="/signup/company" className="text-sky-600 hover:text-sky-700 font-medium">Create Company</Link></p>
              <p className="mt-2">Employee? <Link to="/signup/employee" className="text-pink-600 hover:text-pink-700 font-medium">Join Company</Link></p>
            </div>
          </div>
        </div>
      </div>

      <div className="hidden lg:flex flex-1 relative">
        <div className="absolute inset-0 bg-cover bg-center" style={{ backgroundImage: `url('https://images.unsplash.com/photo-1620562378651-e610bf63da00?auto=format&fit=crop&w=1200&q=80')` }} />
        <div className="absolute inset-0 bg-gradient-to-br from-purple-700/80 via-purple-500/70 to-orange-500/80" />
        <div className="relative z-10 flex items-center justify-center p-12">
          <div className="text-center text-white">
            <div className="w-24 h-24 mx-auto mb-6 rounded-3xl bg-gradient-to-br from-purple-600 to-orange-500 flex items-center justify-center shadow-2xl">
              <span className="text-4xl font-black text-white tracking-tight">SP</span>
            </div>
            <h2 className="text-4xl font-bold mb-4">sitepe</h2>
            <p className="text-xl text-white/90 max-w-md">Construction management simplified. Sites, bills, payments — all in one place.</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
