import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { AboutView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/about", text.aboutTitle, text.aboutDescription);

export default function Page() {
  return <AboutView locale="my" />;
}
