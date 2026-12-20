// The company's own logo for the screen (sidebar top): fetched once per logo, plus how it should sit.
import { useEffect, useState } from 'react';
import api from './managedAxios';

export const LOGO_EVENT = 'sp-company-logo';
const cache = new Map(), SIDE = 24;

// A see-through edge = a cut-out logo ('cut'); a busy photo edge (poster-like) is cropped to its middle band; a plain edge shows whole.
const fitOf = (img) => {
  const canvas = Object.assign(document.createElement('canvas'), { width: SIDE, height: SIDE });
  const pen = canvas.getContext('2d');
  pen.drawImage(img, 0, 0, SIDE, SIDE);
  const px = pen.getImageData(0, 0, SIDE, SIDE).data, edge = [];
  for (let i = 0; i < SIDE; i += 1) [[i, 0], [i, SIDE - 1], [0, i], [SIDE - 1, i]].forEach(([x, y]) => edge.push((y * SIDE + x) * 4));
  if (edge.some(p => px[p + 3] < 200)) return 'cut';
  if (img.naturalWidth / img.naturalHeight >= 2) return 'whole';
  const spread = [0, 1, 2].map((k) => {
    const mean = edge.reduce((s, p) => s + px[p + k], 0) / edge.length;
    return Math.sqrt(edge.reduce((s, p) => s + (px[p + k] - mean) ** 2, 0) / edge.length);
  });
  return Math.max(...spread) < 14 ? 'whole' : 'banner';
};

const READ = { _cancelGroup: 'company-logo', fresh: true };   // a page change never cancels it; never an answer from before a save
const load = async () => {
  const info = (await api.get('/api/company/logo', READ)).data?.logo;
  if (!info) return null;
  if (cache.has(info.id)) return cache.get(info.id);
  const blob = (await api.get('/api/company/logo/image', { ...READ, responseType: 'blob', params: { v: info.id } })).data;
  const img = Object.assign(new Image(), { src: URL.createObjectURL(blob) });
  await img.decode();
  cache.set(info.id, { url: img.src, fit: fitOf(img) });
  return cache.get(info.id);
};

export const useCompanyLogo = (companyId) => {
  const [logo, setLogo] = useState(null);
  useEffect(() => {
    if (!companyId) return undefined;
    let live = true, retry, asked = 0;   // only the newest read may paint (an older answer landing last never brings back the old logo)
    const pull = (tries = 2, mine = ++asked) => load().then(l => live && mine === asked && setLogo(l), () => { if (live && tries > 1 && mine === asked) retry = setTimeout(() => pull(tries - 1), 3000); });   // a failed read keeps what is shown
    const onChange = () => pull();
    onChange();
    window.addEventListener(LOGO_EVENT, onChange);
    return () => { live = false; clearTimeout(retry); window.removeEventListener(LOGO_EVENT, onChange); };
  }, [companyId]);
  return logo;
};
