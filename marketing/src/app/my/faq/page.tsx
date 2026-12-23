import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { FaqView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/faq", text.faqTitle, text.faqDescription);

export default function Page() {
  return <FaqView locale="my" />;
}
