// SitePe brand logo: one public image, cropped by CSS to the full wordmark or the ruby "S" icon.
import React from 'react';

const LOGO_URL = 'https://customer-assets-0z36b82j.emergentagent.net/job_construction-books-5--6d50sbnr/artifacts/474d23d931301b09_IMG-20261220-WA0209.webp';

const CROPS = {
  full: { aspectRatio: '1384 / 616', width: '108.67%', marginLeft: '-4.335%', marginTop: '-40.46%' },
  icon: { aspectRatio: '1 / 1', width: '349.77%', marginLeft: '-22.09%', marginTop: '-139.53%' },
};

export const BrandLogo = ({ variant = 'icon', className = '', style, testId }) => {
  const { aspectRatio, ...crop } = CROPS[variant];
  return (
    <span className={className} data-testid={testId || `brand-logo-${variant}`}
      style={{ display: 'block', flexShrink: 0, overflow: 'hidden', aspectRatio, ...style }}>
      <img src={LOGO_URL} alt="SitePe" draggable={false} style={{ display: 'block', maxWidth: 'none', height: 'auto', ...crop }} />
    </span>
  );
};
