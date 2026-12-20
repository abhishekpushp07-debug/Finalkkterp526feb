// A few still water droplets on glass (decoration only). Each drop: [left, top, size px]; the parent is position: relative.
import React from 'react';
import './dew.css';

export const Dew = ({ drops }) => drops.map(([left, top, size], i) => (
  <i key={`${left}-${top}`} aria-hidden="true" className="lg-dew" style={{ left, top, '--s': `${size}px`, '--d': `${i * 2.3}s` }} />
));
