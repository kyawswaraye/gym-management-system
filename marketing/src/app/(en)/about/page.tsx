import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { AboutView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/about", text.aboutTitle, text.aboutDescription);

export default function Page() {
  return <AboutView locale="en" />;
}
