import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "404 — Page introuvable",
  description: "La ressource demandée n'existe pas ou a été déplacée.",
};

export default function NotFound() {
  return (
    <div className="w-full max-w-[380px] space-y-8">
      {/* Code d'erreur & Titre */}
      <div className="text-center space-y-2.5">
        <div className="inline-flex items-center px-3 py-1 rounded-full bg-royal-50 border border-royal-100 text-royal-700 font-mono text-xs font-semibold">
          ERREUR 404
        </div>

        <h1 className="text-[clamp(1.5rem,3vw,1.75rem)] font-bold tracking-tight text-slate-900">
          Page introuvable
        </h1>

        <p className="text-sm text-slate-500 leading-relaxed">
          La route demandée n&apos;existe pas ou n&apos;est pas encore disponible sur{" "}
          <strong className="font-semibold text-slate-700">Daiky Chatbot</strong>.
        </p>
      </div>

      {/* Diagnostic minimaliste */}
      <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 text-xs flex items-start gap-3">
        <svg
          className="w-4 h-4 text-royal-700 mt-0.5 shrink-0"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <div className="flex-1 space-y-0.5">
          <div className="font-semibold text-slate-800">
            Ressource non répertoriée
          </div>
          <p className="text-[11px] text-slate-500 leading-relaxed">
            Vérifiez l&apos;URL saisie ou retournez à l&apos;accueil de l&apos;application.
          </p>
        </div>
      </div>

      {/* Actions de navigation (Next.js <Link>) */}
      <div className="space-y-2.5">
        <Link
          href="/"
          className="w-full min-h-[44px] py-2.5 px-4 rounded-xl bg-royal-700 hover:bg-royal-800 text-white font-semibold text-sm shadow-sm transition-colors flex items-center justify-center gap-2"
        >
          <svg
            className="w-4 h-4"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="m15 18-6-6 6-6" />
          </svg>
          <span>Retourner à l&apos;accueil</span>
        </Link>
      </div>

      {/* Pied de conteneur */}
      <p className="text-center text-xs text-slate-400 leading-relaxed pt-1">
        Code statut HTTP <code className="text-slate-600 font-mono text-[11px]">404 Not Found</code>
      </p>
    </div>
  );
}