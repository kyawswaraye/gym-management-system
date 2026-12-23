import type { MetadataRoute } from "next";

import { localePath, routes, SITE_URL } from "@/lib/site";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  return routes.flatMap((path) => {
    const english = `${SITE_URL}${localePath("en", path) === "/" ? "" : localePath("en", path)}`;
    const myanmar = `${SITE_URL}${localePath("my", path)}`;
    const languages = { en: english, my: myanmar, "x-default": english };
    return [
      {
        url: english || SITE_URL,
        lastModified: new Date("2026-12-23"),
        changeFrequency: path === "/" ? "weekly" : "monthly",
        priority: path === "/" ? 1 : 0.7,
        alternates: { languages },
      },
      {
        url: myanmar,
        lastModified: new Date("2026-12-23"),
        changeFrequency: path === "/" ? "weekly" : "monthly",
        priority: path === "/" ? 0.9 : 0.6,
        alternates: { languages },
      },
    ];
  });
}
