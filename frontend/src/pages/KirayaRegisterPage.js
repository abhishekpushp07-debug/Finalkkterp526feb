import React from 'react';
import { UsageRegister } from '../components/trips/UsageRegister';
import { KIRAYA_BOOK } from '../components/trips/usageBooks';

export default function KirayaRegisterPage() {
  return <UsageRegister book={KIRAYA_BOOK} testId="kiraya-register-page" />;
}
