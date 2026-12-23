import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { HomeView } from "@/views/home";

const text = t("my");

export const metadata = pageMetadata("my", "/", text.homeTitle, text.homeDescription);

export default function Page() {
  return <HomeView locale="my" />;
}
