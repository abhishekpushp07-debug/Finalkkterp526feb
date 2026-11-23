import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Building2 } from 'lucide-react';
import './CreateCompanyCard.css';

export const CreateCompanyCard = ({ compact = false }) => (
  <Link data-testid="login-create-company" to="/signup/company" className={`ccc${compact ? ' ccc--compact' : ''}`}>
    <span className="ccc__ring" aria-hidden="true" />
    <span className="ccc__face">
      <span className="ccc__gloss" aria-hidden="true" />
      <span className="ccc__ray" aria-hidden="true" data-testid="login-create-company-ray" />
      <span className="ccc__body">
        <span className="ccc__icon"><Building2 /></span>
        <span className="ccc__title" data-testid="login-create-company-title">Create Company</span>
        <span className="ccc__sub">{compact ? 'Start free today' : 'Launch your empire free'}</span>
        {!compact && <span className="ccc__cta">Get Started <ArrowRight /></span>}
      </span>
    </span>
  </Link>
);
