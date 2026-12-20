// SitePe brand logo: the see-through ruby-and-water wordmark (or its ruby "S") on a small glass plate with a few droplets.
import React from 'react';
import { Dew } from './ui/Dew';

const ART = {
  full: ['/brand/sitepe-wordmark.webp', 720, 276, [['6%', '-4px', 10], ['93%', '76%', 8], ['84%', '10%', 5], ['44%', '40%', 7]]],
  icon: ['/brand/sitepe-icon.webp', 160, 160, [['76%', '-3px', 7]]],
};

export const BrandLogo = ({ variant = 'icon', className = '', style, testId }) => {
  const [src, width, height, drops] = ART[variant];
  return (
    <span className={`lg-plate lg-plate--${variant} ${className}`} data-testid={testId || `brand-logo-${variant}`} style={{ '--art': `url(${src})`, ...style }}>
      <img src={src} alt="SitePe" width={width} height={height} draggable={false} /><Dew drops={drops} />
    </span>
  );
};
