import type { Metadata } from "next";
import type { ReactNode } from "react";

import { RootShell } from "@/components/root-shell";
import { t } from "@/lib/copy";
import { SITE_URL } from "@/lib/site";

const text = t("en");

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: text.homeTitle,
    template: "%s | GymPilot MM",
  },
  description: text.homeDescription,
  applicationName: "GymPilot MM",
  authors: [{ name: "GymPilot MM" }],
  creator: "GymPilot MM",
  publisher: "GymPilot MM",
  icons: { icon: "/images/gympilot-mark.png" },
};

export default function EnglishLayout({ children }: { children: ReactNode }) {
  return <RootShell locale="en">{children}</RootShell>;
}
