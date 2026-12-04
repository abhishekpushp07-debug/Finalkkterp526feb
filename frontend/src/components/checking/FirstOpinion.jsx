import React from 'react';
import { Flag, XCircle } from 'lucide-react';
import { formatDate } from '../../services/api';
import { firstOpinionText } from '../../services/makerChecker';

// The first checker's decision on an entry waiting for 2nd Opinion: reject or flag, who, when and why.
export const FirstOpinion = ({ entry, testId }) => {
  const reject = entry.flag_kind === 'reject';
  const Icon = reject ? XCircle : Flag;
  return (
    <div data-testid={testId} style={{ marginTop:7,padding:'6px 10px',borderRadius:8,display:'flex',alignItems:'flex-start',gap:6,
      background: reject ? 'rgba(225,29,72,0.06)' : 'linear-gradient(135deg,rgba(245,158,11,0.08),rgba(251,191,36,0.05))',
      borderLeft: `3px solid ${reject ? '#e11d48' : '#f59e0b'}` }}>
      <Icon style={{ width:11,height:11,color: reject ? '#e11d48' : '#d97706',flexShrink:0,marginTop:2 }} />
      <div style={{ minWidth:0 }}>
        <p style={{ fontSize:10,fontWeight:800,color: reject ? '#9f1239' : '#92400e',margin:0,textTransform:'uppercase',letterSpacing:'0.02em' }} data-testid={`${testId}-who`}>
          1st opinion: {firstOpinionText(entry)}{entry.flagged_at ? ` · ${formatDate(entry.flagged_at)}` : ''}
        </p>
        {entry.flag_reason && <p style={{ fontSize:11,fontWeight:600,color: reject ? '#881337' : '#92400e',margin:'1px 0 0',lineHeight:1.4 }} data-testid={`${testId}-reason`}>{entry.flag_reason}</p>}
      </div>
    </div>
  );
};
