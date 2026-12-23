import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { MemberAppView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/member-app", text.appTitle, text.appDescription);

export default function Page() {
  return <MemberAppView locale="my" />;
}
