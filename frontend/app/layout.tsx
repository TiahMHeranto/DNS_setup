import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TiahM Domain Console",
  description: "Manage local development domains and ports.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
