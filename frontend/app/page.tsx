"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

type Mapping = {
  id: string;
  domain: string;
  port: number;
  created_at: string;
  active: boolean;
  ssl: boolean;
};

type ServiceState = { enabled: boolean; domains: Mapping[] };

const dateFormat = new Intl.DateTimeFormat("en", {
  month: "short",
  day: "numeric",
  year: "numeric",
});

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api${path}`, { cache: "no-store", ...options });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : "The dashboard could not complete the request. Refresh to check your mappings.",
    );
  }
  return response.json();
}

function jsonRequest(method: string, data: object): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
}

export default function DomainConsole() {
  const [mappings, setMappings] = useState<Mapping[] | null>(null);
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState("newest");
  const [domain, setDomain] = useState("");
  const [port, setPort] = useState("");
  const [editing, setEditing] = useState<Mapping | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [copyResult, setCopyResult] = useState<{ domain: string; copied: boolean } | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    request<ServiceState>("/service", { signal: controller.signal })
      .then((service) => {
        setMappings(service.domains);
        setEnabled(service.enabled);
      })
      .catch((failure: Error) => {
        if (!controller.signal.aborted) setError(failure.message);
      });
    return () => controller.abort();
  }, []);

  const all = mappings ?? [];
  const active = enabled ? all.filter((mapping) => mapping.active) : [];
  const paused = all.filter((mapping) => !mapping.active).length;
  const editingDisabled = busy || !enabled;
  const term = query.trim().toLowerCase();
  function routeStatus(mapping: Mapping) {
    if (!mapping.active) return "paused";
    return enabled ? "active" : "offline";
  }
  const visible = all.filter((mapping) => (
    (mapping.domain.includes(term) || String(mapping.port).includes(term)) &&
    (filter === "all" || routeStatus(mapping) === filter)
  )).sort((first, second) => {
    if (sort === "domain") return first.domain.localeCompare(second.domain);
    if (sort === "port") return first.port - second.port || first.domain.localeCompare(second.domain);
    const elapsed = Date.parse(second.created_at) - Date.parse(first.created_at);
    return sort === "oldest" ? -elapsed : elapsed;
  });
  const stats = [
    { label: "Domains", count: all.length, detail: "configured" },
    { label: "Active", count: active.length, detail: `${paused} paused` },
    { label: "Secured", count: active.filter((mapping) => mapping.ssl).length, detail: "with SSL" },
    { label: "Ports", count: new Set(active.map((mapping) => mapping.port)).size, detail: "in use" },
  ];

  async function refresh() {
    setBusy(true);
    setError("");
    setStatus("");
    try {
      const service = await request<ServiceState>("/service");
      setMappings(service.domains);
      setEnabled(service.enabled);
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function toggleService() {
    if (enabled === null) return;
    setBusy(true);
    setError("");
    setStatus("Waiting for approval in the sudo terminal…");
    try {
      const service = await request<ServiceState>("/service", jsonRequest("PUT", { enabled: !enabled }));
      setMappings(service.domains);
      setEnabled(service.enabled);
      setStatus(service.enabled ? "DNS service is on." : "DNS service is off. Saved domains are kept.");
    } catch (failure) {
      setStatus("");
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function change(path: string, options: RequestInit, message: string) {
    setBusy(true);
    setError("");
    setStatus("Waiting for approval in the sudo terminal…");
    try {
      setMappings(await request<Mapping[]>(`/domains${path}`, options));
      setStatus(message);
      return true;
    } catch (failure) {
      setStatus("");
      setError((failure as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function openForm(mapping: Mapping | null) {
    setEditing(mapping);
    setDomain(mapping?.domain ?? "");
    setPort(mapping ? String(mapping.port) : "");
    setError("");
    setStatus("");
    setFormOpen(true);
    dialog.current?.showModal();
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const hostname = domain.trim().toLowerCase();
    if (
      hostname !== editing?.domain && !hostname.endsWith(".test") &&
      !window.confirm(`${hostname} can override a public website on this machine. Continue?`)
    ) return;

    const saved = await change(
      editing ? `/${editing.id}` : "",
      jsonRequest(editing ? "PATCH" : "POST", { domain: hostname, port: Number(port) }),
      editing ? `Updated ${hostname}.` : `Added ${hostname}.`,
    );
    if (saved) dialog.current?.close();
  }

  async function remove(mapping: Mapping) {
    if (!window.confirm(`Delete the local mapping for ${mapping.domain}?`)) return;
    await change(`/${mapping.id}`, { method: "DELETE" }, `Deleted ${mapping.domain}.`);
  }

  async function copyDomain(hostname: string) {
    try {
      await navigator.clipboard.writeText(hostname);
      setCopyResult({ domain: hostname, copied: true });
    } catch {
      setCopyResult({ domain: hostname, copied: false });
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <span className="brand"><span className="brand-mark" aria-hidden="true" />Domain Console</span>
          <span className="topbar-detail">proxy routing</span>
        </div>
      </header>
      <main className="dashboard">
        <div className="page-heading">
          <div>
            <h1>Domains</h1>
            <p>Route each domain name to the port your service listens on.</p>
          </div>
          <div className="heading-actions">
            <button className="service-toggle" type="button" role="switch" aria-checked={enabled === true}
              aria-label="DNS service" disabled={busy || enabled === null} onClick={toggleService}>
              <span className="switch" aria-hidden="true" />
              DNS service {enabled === null ? "" : enabled ? "on" : "off"}
            </button>
            <button className="primary" type="button" onClick={() => openForm(null)} disabled={editingDisabled}>
              Add domain
            </button>
          </div>
        </div>

        <dl className="stats" aria-label="Routing summary">
          {stats.map(({ label, count, detail }) => (
            <div className="stat" key={label}>
              <dt>{label}</dt>
              <dd>{mappings ? count : "—"}</dd>
              <dd className="stat-detail">{detail}</dd>
            </div>
          ))}
        </dl>

        {!formOpen && status && <p className="feedback" role="status">{status}</p>}
        {!formOpen && error && (
          <div className="feedback error" role="alert">
            <span>{error}</span><button type="button" onClick={refresh} disabled={busy}>Refresh</button>
          </div>
        )}

        <section className="panel" aria-label="Configured domains" aria-busy={busy}>
          <div className="filters">
            <input type="search" aria-label="Search domains or ports" placeholder="Search domains or ports"
              value={query} onChange={(event) => setQuery(event.target.value)} />
            <select aria-label="Filter by status" value={filter} onChange={(event) => setFilter(event.target.value)}>
              <option value="all">All statuses</option>
              <option value="active">Active</option>
              <option value="paused">Paused</option>
              <option value="offline">Offline</option>
            </select>
            <select aria-label="Sort domains" value={sort} onChange={(event) => setSort(event.target.value)}>
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
              <option value="domain">Domain A–Z</option>
              <option value="port">Port ascending</option>
            </select>
          </div>

          <div className="table-scroll" tabIndex={0} aria-label="Domain table">
            <table>
              <thead>
                <tr><th scope="col">Domain</th><th scope="col">Port</th><th scope="col">SSL</th>
                  <th scope="col">Status</th><th scope="col">Added</th><th scope="col"><span className="sr-only">Actions</span></th></tr>
              </thead>
              <tbody>
                {visible.map((mapping) => {
                  const address = `${mapping.ssl ? "https" : "http"}://${mapping.domain}`;
                  const state = routeStatus(mapping);
                  return (
                    <tr key={mapping.id}>
                      <th scope="row">
                        <div className="domain-name">
                          <span className="hostname">{mapping.domain}</span>
                          <button className="copy-domain" type="button" title="Copy domain name"
                            aria-label={`Copy domain name ${mapping.domain}`} onClick={() => copyDomain(mapping.domain)}>
                            <span className={copyResult?.domain === mapping.domain && copyResult.copied
                              ? "copied-icon" : "copy-icon"} aria-hidden="true" />
                          </button>
                        </div>
                        {copyResult?.domain === mapping.domain && !copyResult.copied && (
                          <span className="copy-error">Clipboard unavailable. Select the domain name to copy it.</span>
                        )}
                        {state === "active" ? <a className="address" href={address} target="_blank" rel="noreferrer">{address}</a>
                          : <span className="address">{address}</span>}
                      </th>
                      <td className="port">{mapping.port}</td>
                      <td>
                        <button className="inline-control" type="button" role="switch" aria-checked={mapping.ssl}
                          aria-label={`SSL for ${mapping.domain}`} disabled={editingDisabled}
                          onClick={() => change(`/${mapping.id}`, jsonRequest("PATCH", { ssl: !mapping.ssl }),
                            `SSL ${mapping.ssl ? "disabled" : "enabled"} for ${mapping.domain}.`)}>
                          <span className="switch" aria-hidden="true" />{mapping.ssl ? "On" : "Off"}
                        </button>
                      </td>
                      <td>
                        <button className="inline-control status-control" type="button" disabled={editingDisabled}
                          aria-label={`${mapping.active ? "Pause" : "Resume"} ${mapping.domain}`}
                          title={mapping.active ? "Pause domain" : "Resume domain"}
                          onClick={() => change(`/${mapping.id}`, jsonRequest("PATCH", { active: !mapping.active }),
                            `${mapping.active ? "Paused" : "Resumed"} ${mapping.domain}.`)}>
                          <span className={state === "active" ? "status-dot active" : "status-dot"} aria-hidden="true" />
                          {state === "active" ? "Active" : state === "offline" ? "Offline" : "Paused"}
                        </button>
                      </td>
                      <td><time dateTime={mapping.created_at}>{dateFormat.format(new Date(mapping.created_at))}</time></td>
                      <td>
                        <div className="row-actions">
                          <button type="button" aria-label={`Edit ${mapping.domain}`} onClick={() => openForm(mapping)} disabled={editingDisabled}>Edit</button>
                          <button type="button" className="delete" aria-label={`Delete ${mapping.domain}`}
                            onClick={() => remove(mapping)} disabled={editingDisabled}>Delete</button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
                {visible.length === 0 && (
                  <tr><td className="empty" colSpan={6}>
                    {mappings ? all.length ? "No domains match your filters." : "No domains configured yet."
                      : error ? "Domain list unavailable." : "Loading domains…"}
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>
          <footer className="panel-footer">Showing {visible.length} of {all.length} {all.length === 1 ? "domain" : "domains"}</footer>
        </section>
        <span className="sr-only" role="status">
          {copyResult && (copyResult.copied ? `Copied ${copyResult.domain}.` : `Could not copy ${copyResult.domain}.`)}
        </span>
      </main>

      <dialog ref={dialog} aria-labelledby="domain-form-title" onClose={() => {
        setFormOpen(false);
        setError("");
      }}
        onCancel={(event) => { if (busy) event.preventDefault(); }}>
        <form className="domain-form" onSubmit={save}>
          <h2 id="domain-form-title">{editing ? "Edit domain" : "Add domain"}</h2>
          <label htmlFor="domain">
            Domain name
            <input id="domain" name="domain" placeholder="mydns1.test" value={domain}
              onChange={(event) => setDomain(event.target.value)} autoComplete="off" autoCapitalize="none"
              spellCheck={false} maxLength={253} required disabled={busy} />
          </label>
          <label htmlFor="port">
            Port
            <input id="port" name="port" placeholder="8080" type="number" inputMode="numeric"
              min={1} max={65535} value={port} onChange={(event) => setPort(event.target.value)}
              required disabled={busy} />
          </label>
          {formOpen && busy && <p className="feedback" role="status">{status}</p>}
          {formOpen && error && <p className="feedback error" role="alert">{error}</p>}
          <div className="form-actions">
            <button type="button" onClick={() => dialog.current?.close()} disabled={busy}>Cancel</button>
            <button className="primary" type="submit" disabled={busy}>{editing ? "Save changes" : "Add domain"}</button>
          </div>
        </form>
      </dialog>
    </>
  );
}
