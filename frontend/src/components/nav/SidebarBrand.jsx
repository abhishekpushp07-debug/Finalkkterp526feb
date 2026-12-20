// Sidebar top: the company's own logo (Company logo setting) when it has one, else its name; the code stays below.
import React, { useState } from 'react';
import { ImagePlus } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useCompanyLogo } from '../../services/companyLogo';
import { LogoDialog } from '../salary/CompanyLogoButton';
import './SidebarBrand.css';

const isBoss = user => Boolean(user && !user.ca_only && (user.is_owner || user.is_super_admin));

const Mark = ({ logo, name }) => (logo
  ? <><span className={`sidebar-logo sidebar-logo--${logo.fit}`} data-testid="sidebar-company-logo" title={name}><img src={logo.url} alt={name} /></span>
    <h1 data-testid="sidebar-company-name" className="sr-only">{name}</h1></>
  : <h1 data-testid="sidebar-company-name" className="break-words text-xl font-bold text-slate-800">{name}</h1>);

export const SidebarBrand = ({ company: given }) => {
  const company = given || {};
  const { user } = useAuth();
  const logo = useCompanyLogo(company.id);
  const [open, setOpen] = useState(false);
  return (
    <div className="rail-hide min-w-0 flex-1">
      <Mark logo={logo} name={company.name || 'Site Pe'} />
      <p data-testid="sidebar-company-code" className="sidebar-code text-sm text-slate-500 mt-0.5">
        Code: {company.code}
        {isBoss(user) && <button type="button" onClick={() => setOpen(true)} className="sidebar-logo-edit" data-testid="sidebar-company-logo-edit"
          title="Company logo lagao / badlo"><ImagePlus aria-hidden="true" />Logo</button>}
      </p>
      {open && <LogoDialog onClose={() => setOpen(false)} />}
    </div>
  );
};
