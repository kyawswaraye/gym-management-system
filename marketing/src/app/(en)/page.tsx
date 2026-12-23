import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { HomeView } from "@/views/home";

const text = t("en");

export const metadata = pageMetadata("en", "/", text.homeTitle, text.homeDescription);

export default function Page() {
  return <HomeView locale="en" />;
}
