import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { AssistantView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/assistant", text.assistantTitle, text.assistantDescription);

export default function Page() {
  return <AssistantView locale="en" />;
}
