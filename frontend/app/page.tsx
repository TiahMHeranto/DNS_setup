import type { Metadata } from "next";
import { NotifyForm } from "@/components/NotifyForm";

export const metadata: Metadata = {
  title: "Daiky Chatbot — En cours de développement",
  description: "Cette application est en cours de développement.",
};

export default function HomePage() {
  return (
    <div className="w-full max-w-[380px] space-y-8">
      {/* En-tête de statut */}
      <div className="text-center space-y-2.5">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-royal-50 border border-royal-100 text-royal-700 text-[11px] font-semibold tracking-wide uppercase">
          <span>Statut : Build interne</span>
        </div>

        <h1 className="text-[clamp(1.5rem,3vw,1.75rem)] font-bold tracking-tight text-slate-900">
          Daiky Chatbot
        </h1>

        <p className="text-sm text-slate-500 leading-relaxed">
          Cette application est en cours de développement.
        </p>
      </div>

      {/* Bannière d'état technique (Style feedback inline de votre maquette) */}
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
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
        </svg>
        <div className="flex-1 space-y-1">
          <div className="font-semibold text-slate-800">
            Environnement de pré-production
          </div>
          <p className="text-[11px] text-slate-500 leading-relaxed">
            L&apos;orchestration conversationnelle et l&apos;indexation documentaire sont actuellement en phase d&apos;intégration.
          </p>
        </div>
      </div>

      {/* Formulaire de notification (Client Component isolé) */}
      <NotifyForm />

      {/* Séparateur & Note de provisionnement */}
      <div className="pt-2 space-y-4">
        <div className="relative flex items-center justify-center">
          <div className="border-t border-slate-200 w-full" />
          <span className="bg-white px-3 text-[11px] font-mono text-slate-400 whitespace-nowrap">
            ENV: STAGING
          </span>
          <div className="border-t border-slate-200 w-full" />
        </div>

        <p className="text-center text-xs text-slate-400 leading-relaxed">
          L&apos;accès anticipé est restreint aux équipes autorisées (<code className="text-slate-600 font-mono text-[11px]">role: beta_tester</code>).
        </p>
      </div>
    </div>
  );
}