import React from 'react';
import { AgreementsPanel } from '../components/trips/AgreementsPanel';
import { UsageRegister } from '../components/trips/UsageRegister';
import { KIRAYA_BOOK } from '../components/trips/usageBooks';

const VIEWS = [{ key: 'agreements', label: KIRAYA_BOOK.agreement.tab, View: AgreementsPanel }];

export default function KirayaRegisterPage() {
  return <UsageRegister book={KIRAYA_BOOK} testId="kiraya-register-page" views={VIEWS} />;
}
