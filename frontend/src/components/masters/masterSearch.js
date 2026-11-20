import axios from '../../services/managedAxios';

// Server search over the whole master list (no 200-row cap) for filter dropdowns.
const smart = (path, params) => axios.get(`/api/masters/smart/${path}`, { params: { limit: 60, ...params } });
const typeLabel = p => (p.party_type || '').replace(/_/g, ' ');

export const searchItemOptions = search => smart('items', { search })
  .then(r => (r.data.items || []).map(i => ({ value: i.id, label: i.name })));

export const partySearcher = ({ partyType, types, withType = false } = {}) => search => smart('parties', { search, party_type: partyType })
  .then(r => (r.data.parties || []).filter(p => !types || types.includes(p.party_type))
    .map(p => ({ value: p.id, label: withType ? `${p.name} (${typeLabel(p)})` : p.name })));
