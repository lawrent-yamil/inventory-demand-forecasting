import type { Metadata } from "next";
import Link from "next/link";

import { ThemeToggle } from "@/components/ThemeToggle";

import "./globals.css";

// Runs before the page paints: applies the saved theme, or the system preference,
// so dark mode users never see a flash of the light theme.
const themeScript = `(() => {
  let theme = null;
  try { theme = localStorage.getItem("theme"); } catch {}
  if (theme !== "light" && theme !== "dark") {
    theme = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.classList.toggle("dark", theme === "dark");
})();`;

export const metadata: Metadata = {
  title: "Inventory Demand Forecasting",
  description: "Inventory management with sales-based demand forecasting.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="antialiased">
        <header className="border-b border-line bg-surface">
          <nav className="mx-auto flex max-w-6xl items-center gap-8 px-4 py-4 sm:px-6">
            <Link href="/" className="font-semibold tracking-tight">
              Inventory Forecast
            </Link>
            <div className="flex gap-5 text-sm text-muted">
              <Link href="/" className="hover:text-foreground">
                Dashboard
              </Link>
              <Link href="/products" className="hover:text-foreground">
                Products
              </Link>
            </div>
            <div className="ml-auto">
              <ThemeToggle />
            </div>
          </nav>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">{children}</main>
      </body>
    </html>
  );
}
