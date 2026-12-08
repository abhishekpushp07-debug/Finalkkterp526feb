import React from 'react';
import { UsageRegister } from '../components/trips/UsageRegister';
import { TRIP_BOOK } from '../components/trips/usageBooks';

export default function TripRegisterPage() {
  return <UsageRegister book={TRIP_BOOK} testId="trip-register-page" />;
}
