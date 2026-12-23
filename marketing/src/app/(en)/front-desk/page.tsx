import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { DeskView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/front-desk", text.deskPageTitle, text.deskDescription);

export default function Page() {
  return <DeskView locale="en" />;
}
