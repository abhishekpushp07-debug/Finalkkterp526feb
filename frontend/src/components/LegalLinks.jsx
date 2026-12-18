// Privacy Policy and Delete account, under the sign-in page, so Play Store reviewers find them.
import React from 'react';
import { Link } from 'react-router-dom';

const LINKS = [['/privacy', 'Privacy Policy', 'login-privacy-link'], ['/delete-account', 'Delete account', 'login-delete-account-link']];

export const LegalLinks = () => (
  <nav aria-label="Legal" data-testid="login-legal-links" style={{ display: 'flex', justifyContent: 'center', gap: 16, marginTop: 14, position: 'relative', zIndex: 1 }}>
    {LINKS.map(([to, label, testId]) => (
      <Link key={to} to={to} data-testid={testId} style={{ fontSize: 11, fontWeight: 700, color: '#0f766e', textDecoration: 'underline', textUnderlineOffset: 3 }}>{label}</Link>
    ))}
  </nav>
);
