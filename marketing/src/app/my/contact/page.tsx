import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { ContactView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/contact", text.contactTitle, text.contactDescription);

export default function Page() {
  return <ContactView locale="my" />;
}
