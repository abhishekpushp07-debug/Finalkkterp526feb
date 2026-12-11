import React from 'react';
import { ChevronLeft, Expand, PictureInPicture2 } from 'lucide-react';
import { toast } from 'sonner';
import { setDrillPopup } from '../hooks/useDrillPage';

// Pieces every drill-down shell shares when it opens as a full page (plan 11 Dec).
export const drillPageProps = page => (page ? { 'data-drill-page': '' } : {});

export const DrillBack = ({ page, onClose, testId = 'drill-back-btn', tone = 'light' }) => (page ? (
  <button type="button" onClick={e => { e.stopPropagation(); onClose(); }} data-testid={testId} aria-label="Back"
    className={`drill-back drill-back-${tone}`}>
    <ChevronLeft className="h-4 w-4" />Back
  </button>
) : null);

const AREA_NAME = { insights: 'Insights aur Salary', status: 'Current Status' };

export const DrillStyleSwitch = ({ area, page, testId = 'drill-style-switch', tone = 'light' }) => {
  const label = page ? 'Purane popup jaisa dikhaiye' : 'Poore page par dikhaiye';
  const flip = e => {
    e.stopPropagation();
    setDrillPopup(area, page);
    toast.success(`${AREA_NAME[area] || 'Ye'} drill-down ab ${page ? 'popup' : 'poore page'} me khulenge`);
  };
  return (
    <button type="button" onClick={flip} data-testid={testId} aria-label={label} title={label}
      className={`drill-switch drill-switch-${tone}`}>
      {page ? <PictureInPicture2 className="h-4 w-4" /> : <Expand className="h-4 w-4" />}
    </button>
  );
};

// Thin line under the filters while new figures load; the old figures stay on screen meanwhile.
export const UpdatingLine = ({ show, testId = 'drilldown-updating' }) => (show ? (
  <div data-testid={testId} className="dd-updating" role="status" aria-label="Updating"><span /></div>
) : null);
