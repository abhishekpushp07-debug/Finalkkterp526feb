import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { errText, LrShell } from '../components/labour/lrKit';
import { AgreementsPanel } from '../components/trips/AgreementsPanel';
import { Tabs } from '../components/trips/UsageRegister';
import { feeApi } from '../components/trips/tripKit';
import { FeeEntries } from '../components/fees/FeeEntries';

const FEE_BOOK = {
  p: 'fe', api: feeApi, registerTab: 'Fee entry',
  agreement: { p: 'fa', name: 'Fee agreement', tab: 'Agreement (har mahine)', who: 'Consultant', item: 'Kis kaam ki fees', itemShort: 'Kaam',
    itemHint: 'Architect retainer, site engineer mahina', rule: "Tay mahine ki fees: har mahine shuru wali tareekh ko poore mahine ka 'dena hai' apne aap banta hai (Checking me jata hai). Kharcha payment par." },
};
const VIEWS = [{ key: 'agreements', label: FEE_BOOK.agreement.tab }];

export default function FeeRegisterPage() {
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [parties, setParties] = useState([]);
  const [rights, setRights] = useState({});
  const [ready, setReady] = useState(false);
  const siteList = (sites || []).filter(s => s.id);
  useEffect(() => { feeApi.parties().then(d => { setParties(d.parties); setRights(d.rights); setReady(true); }).catch(e => toast.error(errText(e, 'Consultant list load nahi hui'))); }, []);
  const view = params.get('view') === 'agreements' ? 'agreements' : 'register';
  return (
    <LrShell testId="fee-register-page" eyebrow="Consultant · Fees" title="Fee Register"
      subtitle="Consultant ki fees: har fee entry (tareekh, site, kaam / stage / visit, rakam, GST, TDS) khud hi bill hai aur Checking me jaati hai. Tay mahine ki fees ke liye agreement. TDS payment par katta hai; kharcha payment par.">
      {ready && !parties.length && <p className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" data-testid="fe-no-party">Abhi koi consultant nahi. Parties me party type banaiye jiska hisaab 'Fees' ho (Parties → Hisaab ka tareeka), phir us type ki party jodiye.</p>}
      <Tabs book={FEE_BOOK} views={VIEWS} view={view} onPick={k => setParams(k === 'register' ? {} : { view: k }, { replace: true })} />
      {view === 'agreements' ? <AgreementsPanel book={FEE_BOOK} parties={parties} sites={siteList} rights={rights} />
        : <FeeEntries parties={parties} sites={siteList} rights={rights} />}
    </LrShell>
  );
}
