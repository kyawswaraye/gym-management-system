import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { DeskView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/front-desk", text.deskPageTitle, text.deskDescription);

export default function Page() {
  return <DeskView locale="my" />;
}
