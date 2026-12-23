export const SITE_URL = "https://gympilotmm.com";
export const MAIL = "hello@gympilotmm.com";

export const routes = [
  "/",
  "/product",
  "/front-desk",
  "/training",
  "/member-app",
  "/assistant",
  "/pricing",
  "/about",
  "/faq",
  "/contact",
] as const;

export type RoutePath = (typeof routes)[number];
export type Locale = "en" | "my";

export function localePath(locale: Locale, path: RoutePath | string): string {
  if (locale === "en") return path;
  return path === "/" ? "/my" : `/my${path}`;
}

export function switchLocalePath(locale: Locale, pathname: string): string {
  const other: Locale = locale === "en" ? "my" : "en";
  const stripped = pathname === "/my" || pathname.startsWith("/my/")
    ? pathname.slice(3) || "/"
    : pathname || "/";
  const normalized = stripped.endsWith("/") && stripped !== "/" ? stripped.slice(0, -1) : stripped;
  return localePath(other, normalized);
}
