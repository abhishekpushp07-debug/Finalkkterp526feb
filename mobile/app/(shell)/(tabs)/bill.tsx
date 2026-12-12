import { BILL_TABS } from "@/src/content";
import { Hub } from "@/src/Hub";

export default function Bill() {
  return <Hub title="Bill" testID="bill" tabs={BILL_TABS} />;
}
