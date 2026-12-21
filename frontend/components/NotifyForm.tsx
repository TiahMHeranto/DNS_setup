"use client";

import { useState, type FormEvent } from "react";

export function NotifyForm() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "success">("idle");

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!email.trim()) return;

    setStatus("loading");
    setTimeout(() => {
      setStatus("success");
      setEmail("");
    }, 600);
  }

  return (
    <div className="space-y-4">
      {status === "success" ? (
        <div
          role="status"
          className="p-3.5 rounded-xl border border-royal-200 bg-royal-50 text-royal-900 text-xs flex items-start gap-3"
        >
          <svg
            className="w-4 h-4 text-royal-700 mt-0.5 shrink-0"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
          >
            <path d="M20 6 9 17l-5-5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <div className="space-y-0.5">
            <p className="font-semibold">Notification activée</p>
            <p className="text-[11px] text-royal-800/90 leading-relaxed">
              Vous recevrez une alerte dès l&apos;ouverture officielle de l&apos;instance Daiky Chatbot.
            </p>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label
              htmlFor="notify-email"
              className="block text-xs font-semibold text-slate-700 mb-1.5"
            >
              Être informé du déploiement
            </label>
            <input
              id="notify-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nom@entreprise.com"
              className="w-full px-3.5 py-2.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-royal-700 focus:ring-2 focus:ring-royal-700/15 transition-all"
            />
          </div>

          <button
            type="submit"
            disabled={status === "loading"}
            className="w-full min-h-[44px] py-2.5 px-4 rounded-xl bg-royal-700 hover:bg-royal-800 disabled:opacity-70 text-white font-semibold text-sm shadow-sm transition-colors flex items-center justify-center gap-2 cursor-pointer"
          >
            {status === "loading" ? (
              <span>Enregistrement...</span>
            ) : (
              <>
                <svg
                  className="w-4 h-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
                  <path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
                </svg>
                <span>M&apos;avertir au lancement</span>
              </>
            )}
          </button>
        </form>
      )}
    </div>
  );
}