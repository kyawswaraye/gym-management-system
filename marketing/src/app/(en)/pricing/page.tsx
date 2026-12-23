import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { PricingView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/pricing", text.pricingTitle, text.pricingDescription);

export default function Page() {
  return <PricingView locale="en" />;
}
