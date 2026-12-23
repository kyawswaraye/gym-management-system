import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { AssistantView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/assistant", text.assistantTitle, text.assistantDescription);

export default function Page() {
  return <AssistantView locale="my" />;
}
