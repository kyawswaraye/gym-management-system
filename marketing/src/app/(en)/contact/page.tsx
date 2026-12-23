import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { ContactView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/contact", text.contactTitle, text.contactDescription);

export default function Page() {
  return <ContactView locale="en" />;
}
