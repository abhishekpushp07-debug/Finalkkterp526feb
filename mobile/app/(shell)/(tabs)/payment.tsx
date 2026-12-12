import { PAYMENT_TABS } from "@/src/content";
import { Hub } from "@/src/Hub";

export default function Payment() {
  return <Hub title="Payment" testID="payment" tabs={PAYMENT_TABS} />;
}
