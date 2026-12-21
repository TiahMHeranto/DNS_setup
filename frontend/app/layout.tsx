import type { Metadata } from "next";
import { Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-jakarta",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "Daiky Chatbot — Espace IA Entreprise",
    template: "%s | Daiky Chatbot",
  },
  description:
    "Assistant conversationnel intelligent sécurisé. Application actuellement en cours de développement.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className={`${jakarta.variable} ${jetbrainsMono.variable} h-full`}>
      <body className="min-h-dvh bg-white text-slate-900 font-sans antialiased flex flex-col justify-between selection:bg-royal-100 selection:text-royal-900">
        {/* TOP BAR MINIMALISTE (Alignée sur votre design system) */}
        <header className="w-full px-6 sm:px-10 py-5 flex items-center justify-between border-b border-slate-100">
          <Link
            href="/"
            className="flex items-center gap-2.5 group focus:outline-none focus-visible:ring-2 focus-visible:ring-royal-700 rounded-lg"
          >
            <div className="w-8 h-8 rounded-lg bg-royal-700 flex items-center justify-center text-white transition-transform group-hover:scale-[1.03]">
              <svg
                className="w-4 h-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M12 8V4H8" />
                <rect width="16" height="12" x="4" y="8" rx="2" />
                <path d="M2 14h2" />
                <path d="M20 14h2" />
                <path d="M15 13v2" />
                <path d="M9 13v2" />
              </svg>
            </div>
            <span className="font-bold text-base tracking-tight text-slate-900">
              Daiky Chatbot
            </span>
          </Link>

          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-royal-600 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-royal-700" />
            </span>
            <span className="font-medium">v0.1 • En développement</span>
          </div>
        </header>

        {/* CONTENU PRINCIPAL */}
        <main className="flex-1 flex items-center justify-center px-4 py-12">
          {children}
        </main>

        {/* FOOTER MINIMALISTE */}
        <footer className="w-full px-6 py-4 border-t border-slate-100 text-center text-[11px] text-slate-400">
          Daiky Chatbot • Architecture sécurisée &amp; souveraine • Propulsé par Next.js
        </footer>
      </body>
    </html>
  );
}