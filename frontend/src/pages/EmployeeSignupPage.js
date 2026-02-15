import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Building2, Phone, Lock, User, ArrowRight, Loader2, Clock } from 'lucide-react';
import { toast } from 'sonner';

const EmployeeSignupPage = () => {
  const navigate = useNavigate();
  const { signupEmployee } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [formData, setFormData] = useState({
    companyCode: '',
    name: '',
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
      await signupEmployee(
        formData.companyCode,
        formData.phone,
        formData.password,
        formData.name
      );
      setSuccess(true);
      toast.success('Registration successful!');
    } catch (error) {
      const message = error.response?.data?.detail || 'Registration failed';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8 bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="w-full max-w-md">
          <div className="glass-card p-8 text-center">
            <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center">
              <Clock className="w-10 h-10 text-slate-800" />
            </div>
            <h1 className="text-2xl font-bold text-slate-800 mb-2">Pending Approval</h1>
            <p className="text-slate-500 mb-6">
              Your registration has been submitted. Please wait for the admin to approve your account.
            </p>
            
            <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 mb-6">
              <p className="text-sm text-yellow-800">
                You will be able to login once your admin approves your registration and assigns you a designation.
              </p>
            </div>

            <Button 
              onClick={() => navigate('/login')}
              className="btn-glossy-accent w-full h-12"
              data-testid="go-login-btn"
            >
              Go to Login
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
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-pink-400 to-pink-600 flex items-center justify-center">
              <User className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-800">Join Company</h1>
            <p className="text-slate-500 mt-2">Register as an employee</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="companyCode">Company Code</Label>
              <div className="relative">
                <Building2 className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="companyCode"
                  type="text"
                  placeholder="4-digit company code"
                  className="input-glossy pl-12"
                  value={formData.companyCode}
                  onChange={(e) => setFormData({ ...formData, companyCode: e.target.value })}
                  required
                  maxLength={4}
                  data-testid="employee-company-code"
                />
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Get this code from your company admin
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="name">Your Name</Label>
              <div className="relative">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <Input
                  id="name"
                  type="text"
                  placeholder="Your full name"
                  className="input-glossy pl-12"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                  data-testid="employee-name"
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
                  data-testid="employee-phone"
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
                  data-testid="employee-password"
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
                  data-testid="employee-confirm-password"
                />
              </div>
            </div>

            <Button 
              type="submit" 
              className="btn-glossy-secondary w-full h-12 mt-6"
              disabled={loading}
              data-testid="employee-signup-submit"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <>
                  Register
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
            <p className="mt-2">
              Want to create a company?{' '}
              <Link to="/signup/company" className="text-pink-600 hover:text-pink-700 font-medium">
                Create Company
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EmployeeSignupPage;
