import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { FaqView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/faq", text.faqTitle, text.faqDescription);

export default function Page() {
  return <FaqView locale="en" />;
}
