import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { MemberAppView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/member-app", text.appTitle, text.appDescription);

export default function Page() {
  return <MemberAppView locale="en" />;
}
