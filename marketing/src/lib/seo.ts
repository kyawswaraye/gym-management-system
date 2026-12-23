import type { Metadata } from "next";

import { localePath, SITE_URL, type Locale, type RoutePath } from "./site";

const ogImage = "/images/hero-floor.jpg";

export function pageMetadata(
  locale: Locale,
  path: RoutePath,
  title: string,
  description: string,
): Metadata {
  const canonical = localePath(locale, path);
  const english = localePath("en", path);
  const myanmar = localePath("my", path);

  return {
    metadataBase: new URL(SITE_URL),
    title: { absolute: title },
    description,
    alternates: {
      canonical,
      languages: {
        en: english,
        my: myanmar,
        "x-default": english,
      },
    },
    openGraph: {
      type: "website",
      locale: locale === "my" ? "my_MM" : "en_US",
      alternateLocale: locale === "my" ? ["en_US"] : ["my_MM"],
      url: canonical,
      siteName: "GymPilot MM",
      title,
      description,
      images: [{ url: ogImage, width: 1280, height: 720, alt: "GymPilot MM" }],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [ogImage],
    },
    robots: {
      index: true,
      follow: true,
    },
  };
}
