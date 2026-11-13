import React, { useEffect, useRef, useState } from 'react';

// Mounts heavy below-the-fold content (e.g. charts) only when it scrolls near the screen.
export const WhenVisible = ({ children, fallback = null, margin = '300px' }) => {
  const ref = useRef(null);
  const [visible, setVisible] = useState(typeof IntersectionObserver === 'undefined');
  useEffect(() => {
    if (visible || !ref.current) return undefined;
    const observer = new IntersectionObserver(entries => {
      if (entries.some(e => e.isIntersecting)) { setVisible(true); observer.disconnect(); }
    }, { rootMargin: margin });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [visible, margin]);
  return visible ? children : <div ref={ref} data-testid="when-visible-placeholder">{fallback}</div>;
};
