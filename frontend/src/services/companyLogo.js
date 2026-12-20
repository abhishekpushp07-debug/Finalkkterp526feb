// The company's own logo for the screen (sidebar top): fetched once per logo, plus how it should sit.
import { useEffect, useState } from 'react';
import api from './managedAxios';

export const LOGO_EVENT = 'sp-company-logo';
const cache = new Map();
const SIDE = 24;

// A busy photo edge (a poster-like logo) is cropped to its middle band; a plain or see-through edge shows whole.
const fitOf = (img) => {
  if (img.naturalWidth / img.naturalHeight >= 2) return 'whole';
  const canvas = Object.assign(document.createElement('canvas'), { width: SIDE, height: SIDE });
  const pen = canvas.getContext('2d');
  pen.drawImage(img, 0, 0, SIDE, SIDE);
  const px = pen.getImageData(0, 0, SIDE, SIDE).data, edge = [];
  for (let i = 0; i < SIDE; i += 1) [[i, 0], [i, SIDE - 1], [0, i], [SIDE - 1, i]].forEach(([x, y]) => edge.push((y * SIDE + x) * 4));
  if (edge.some(p => px[p + 3] < 200)) return 'whole';
  const spread = [0, 1, 2].map((k) => {
    const mean = edge.reduce((s, p) => s + px[p + k], 0) / edge.length;
    return Math.sqrt(edge.reduce((s, p) => s + (px[p + k] - mean) ** 2, 0) / edge.length);
  });
  return Math.max(...spread) < 14 ? 'whole' : 'banner';
};

const load = async () => {
  const info = (await api.get('/api/company/logo')).data?.logo;
  if (!info) return null;
  if (cache.has(info.id)) return cache.get(info.id);
  const blob = (await api.get('/api/company/logo/image', { responseType: 'blob', params: { v: info.id } })).data;
  const img = new Image();
  img.src = URL.createObjectURL(blob);
  await img.decode();
  const logo = { url: img.src, fit: fitOf(img) };
  cache.set(info.id, logo);
  return logo;
};

export const useCompanyLogo = (companyId) => {
  const [logo, setLogo] = useState(null);
  useEffect(() => {
    if (!companyId) return undefined;
    let live = true;
    const pull = () => load().then(l => live && setLogo(l), () => live && setLogo(null));
    pull();
    window.addEventListener(LOGO_EVENT, pull);
    return () => { live = false; window.removeEventListener(LOGO_EVENT, pull); };
  }, [companyId]);
  return logo;
};
