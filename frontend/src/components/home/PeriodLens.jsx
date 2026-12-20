// Home period chips on a glass track; the chosen one sits under a clear droplet lens that slides with a spring and stretches as it moves.
import React, { useEffect, useRef } from 'react';
import { Droplet } from '../ui/droplet';
import { todayIST } from '../../utils/istDate';
import { GhostButton } from './HomeKit';
import { keepRange, RANGES, rangeFrom } from './homeRange';

const STRETCH = [{ scale: '1 1' }, { scale: '1.16 0.86', offset: 0.32 }, { scale: '0.96 1.05', offset: 0.68 }, { scale: '1 1' }];
const calm = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

export const PeriodLens = ({ tk, from, to, setFilters }) => {   // a chip is chosen only while the period also ends today
  const track = useRef(null), seen = useRef(from);
  useEffect(() => {
    if (seen.current === from) return;
    seen.current = from;
    if (!calm()) track.current?.querySelector('.lg-drop')?.animate?.(STRETCH, { duration: 560, easing: 'ease-out' });
  }, [from]);
  return <div ref={track} className="lg-drop-host hp-lens" data-testid="home-range-chips">
    {RANGES.map(([label, d]) => { const fd = rangeFrom(d); return <GhostButton key={label} tk={tk} drop active={from === fd && to === todayIST()}
      onClick={() => { keepRange(d); setFilters(f => ({ ...f, from_date: fd, to_date: todayIST() })); }} data-testid={`home-range-${label}`}>{label === 'All' ? 'All time' : label}</GhostButton>; })}
    <Droplet active={`${from}|${to}`} testId="home-range-droplet" />
  </div>;
};
