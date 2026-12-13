import type { Metadata } from "next";
import "@fontsource-variable/manrope";
import "@fontsource-variable/noto-sans";
import "@fontsource/ibm-plex-mono/400.css";
import "./globals.css";
import Shell from "./shell";
const base = process.env.SITE_URL || "http://localhost:3000";
export const metadata: Metadata = {
  metadataBase: new URL(base),
  title: "ArchMentor AI — ИИ-наставник по архитектуре",
  description:
    "Учись рисунку и черчению в Алматы. Анализ фотографии работы, разметка ошибок и пошаговый план исправления.",
  alternates: { languages: { ru: "/", kk: "/?lang=kk", en: "/?lang=en" } },
  openGraph: {
    title: "ArchMentor AI",
    description: "Персональный наставник по архитектуре и дизайну.",
    type: "website",
    url: base,
  },
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    // Extensions can add classes to <html> before hydration. Keep child checks enabled.
    <html lang="ru" suppressHydrationWarning>
      <head>
        {/* The site already has a dark palette. Preserve SVG strokes and photo colours. */}
        <meta name="darkreader-lock" content="" />
      </head>
      <body>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: JSON.stringify({
              "@context": "https://schema.org",
              "@graph": [
                { "@type": "Organization", name: "ArchMentor AI", url: base },
                {
                  "@type": "SoftwareApplication",
                  name: "ArchMentor AI",
                  applicationCategory: "EducationalApplication",
                  operatingSystem: "Web",
                  offers: { "@type": "Offer", price: 0, priceCurrency: "KZT" },
                },
              ],
            }),
          }}
        />
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
