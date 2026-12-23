import type { ReactNode } from "react";
import localFont from "next/font/local";

import { JsonLd } from "@/components/json-ld";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import type { Locale } from "@/lib/site";

import "@/app/globals.css";

const latin = localFont({
  src: "../fonts/noto-sans-latin.woff2",
  variable: "--font-latin",
  display: "swap",
  weight: "100 900",
  adjustFontFallback: false,
});

const myanmar = localFont({
  src: "../fonts/noto-sans-myanmar.woff2",
  variable: "--font-myanmar",
  display: "swap",
  weight: "100 900",
  adjustFontFallback: false,
});

export function RootShell({ locale, children }: { locale: Locale; children: ReactNode }) {
  return (
    <html lang={locale === "my" ? "my" : "en"} className={`${latin.variable} ${myanmar.variable}`}>
      <body>
        <JsonLd locale={locale} />
        <SiteHeader locale={locale} />
        {children}
        <SiteFooter locale={locale} />
      </body>
    </html>
  );
}
