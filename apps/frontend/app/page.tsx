"use client";

import { useEffect, useState } from "react";
import { exchangeCode, login, logout, token } from "../lib/oidc";

type User = {
  sub: string;
  email?: string;
  name?: string;
  roles: string[];
};

type Service = {
  id: string;
  name: string;
  url: string;
  description: string;
  category: string;
  status: string;
  required_roles: string[];
  protected: boolean;
};

type AuditEvent = {
  id: number;
  event: string;
  decision: string;
  actor_email?: string;
  resource?: string | null;
  details: Record<string, unknown>;
  created_at: string;
};

type AdminUser = {
  id: string;
  username?: string;
  email?: string;
  firstName?: string;
  lastName?: string;
  enabled: boolean;
  emailVerified: boolean;
  requiredActions: string[];
  roles: string[];
};

type Role = {
  id: string;
  name: string;
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const accessToken = token();
  const headers = new Headers(init?.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(`${apiUrl}${path}`, {
    ...init,
    headers
  });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json();
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [services, setServices] = useState<Service[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [adminUsers, setAdminUsers] = useState<AdminUser[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [activePanel, setActivePanel] = useState<"services" | "audit" | "users">("services");
  const [adminError, setAdminError] = useState<string | null>(null);
  const [adminLoading, setAdminLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function boot() {
      let wasHandlingCallback = false;
      try {
        const url = new URL(window.location.href);
        const code = url.searchParams.get("code");
        const state = url.searchParams.get("state");
        if (code && state) {
          wasHandlingCallback = true;
          await exchangeCode(code, state);
          window.history.replaceState({}, "", "/");
        }

        const existingToken = token();
        if (!existingToken) {
          setLoading(false);
          return;
        }

        const me = await api<User>("/me");
        const visibleServices = await api<Service[]>("/services");
        setUser(me);
        setServices(visibleServices);
      } catch (err) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("id_token");
        if (wasHandlingCallback) {
          setError(err instanceof Error ? err.message : "Erreur inconnue");
        } else {
          setError(null);
        }
      } finally {
        setLoading(false);
      }
    }
    boot();
  }, []);

  async function refreshAdminData() {
    setAdminLoading(true);
    setAdminError(null);
    try {
      const auditEvents = await api<AuditEvent[]>("/admin/audit");
      const keycloakUsers = await api<AdminUser[]>("/admin/users");
      const keycloakRoles = await api<Role[]>("/admin/roles");
      setAudit(auditEvents);
      setAdminUsers(keycloakUsers);
      setRoles(keycloakRoles);
    } catch (err) {
      setAdminError(err instanceof Error ? err.message : "Chargement admin impossible");
    } finally {
      setAdminLoading(false);
    }
  }

  async function changeRole(userId: string, roleName: string, action: "add" | "remove") {
    try {
      await api<{ ok: boolean }>(`/admin/users/${userId}/roles/${roleName}`, {
        method: action === "add" ? "POST" : "DELETE"
      });
      await refreshAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de mise a jour du role");
    }
  }

  async function requireTotp(userId: string) {
    try {
      await api<{ ok: boolean }>(`/admin/users/${userId}/require-totp`, { method: "POST" });
      await refreshAdminData();
    } catch (err) {
      setAdminError(err instanceof Error ? err.message : "Activation OTP impossible");
    }
  }

  async function openPanel(panel: "services" | "audit" | "users") {
    setActivePanel(panel);
    if ((panel === "audit" && !audit.length) || (panel === "users" && !adminUsers.length)) {
      await refreshAdminData();
    }
  }

  if (loading) return <main className="shell">Chargement...</main>;

  if (!user) {
    return (
      <main className="shell">
        <section className="hero">
          <p className="eyebrow">Keycloak OIDC</p>
          <h1>Cyber Lab Portal</h1>
          <p>Portail Next.js connecte a Keycloak, FastAPI, PostgreSQL et RBAC.</p>
          {error && <div className="error">{error}</div>}
          <button onClick={login}>Se connecter</button>
        </section>
      </main>
    );
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Session SSO</p>
          <h1>Cyber Lab Portal</h1>
        </div>
        <button className="secondary" onClick={logout}>Logout</button>
      </header>

      <section className="summary">
        <div>
          <span>Utilisateur</span>
          <strong>{user.email || user.sub}</strong>
        </div>
        <div>
          <span>Roles</span>
          <strong>{user.roles.join(", ") || "aucun"}</strong>
        </div>
        <div>
          <span>Services</span>
          <strong>{services.length}</strong>
        </div>
      </section>

      {error && <div className="error">{error}</div>}

      <section className="grid">
        {services.map((service) => (
          <article className="card" key={service.id}>
            <div className="cardline">
              <span className="pill">{service.category}</span>
              <span>{service.status}</span>
            </div>
            <h2>{service.name}</h2>
            <p>{service.description}</p>
            <p className="roles">Roles: {service.required_roles.join(", ")}</p>
            {service.url.startsWith("#") ? (
              <button
                onClick={() => {
                  void openPanel(service.id === "audit-logs" ? "audit" : service.id === "user-admin" ? "users" : "services");
                  window.location.hash = service.url.slice(1);
                }}
              >
                Ouvrir
              </button>
            ) : (
              <a href={service.url}>Ouvrir</a>
            )}
          </article>
        ))}
      </section>

      {activePanel === "audit" && (
        <section className="audit-panel">
          <div className="audit-title">
            <div>
              <p className="eyebrow">Supervision legere</p>
              <h2>Audit logs</h2>
            </div>
            <span>{audit.length} evenements</span>
          </div>
          {adminLoading && <p>Chargement des donnees admin...</p>}
          {adminError && <div className="error">{adminError}</div>}
          {!audit.length && <p>Aucun evenement d'audit disponible pour le moment.</p>}
          <div className="audit-table">
            <div className="audit-head">
              <span>Date</span>
              <span>Evenement</span>
              <span>Decision</span>
              <span>Acteur</span>
              <span>Details</span>
            </div>
            {audit.slice(0, 25).map((event) => (
              <div className="audit-row" key={event.id}>
                <span>{new Date(event.created_at).toLocaleString()}</span>
                <strong>{event.event}</strong>
                <span className={event.decision === "allow" ? "allow" : "deny"}>{event.decision}</span>
                <span>{event.actor_email || "-"}</span>
                <code>{JSON.stringify(event.details)}</code>
              </div>
            ))}
          </div>
        </section>
      )}

      {activePanel === "users" && (
        <section className="admin-panel">
          <div className="audit-title">
            <div>
              <p className="eyebrow">Administration Keycloak</p>
              <h2>Gestion utilisateurs</h2>
            </div>
            <span>{adminUsers.length} comptes</span>
          </div>
          {adminLoading && <p>Chargement des utilisateurs Keycloak...</p>}
          {adminError && <div className="error">{adminError}</div>}
          <div className="user-list">
            {adminUsers.map((entry) => (
              <article className="user-card" key={entry.id}>
                <div>
                  <h3>{entry.email || entry.username}</h3>
                  <p>{[entry.firstName, entry.lastName].filter(Boolean).join(" ") || entry.id}</p>
                  <p className="roles">Roles actuels: {entry.roles.join(", ") || "aucun"}</p>
                  <p className="roles">Actions requises: {entry.requiredActions.join(", ") || "aucune"}</p>
                </div>
                <div className="role-actions">
                  <button
                    className={entry.requiredActions.includes("CONFIGURE_TOTP") ? "secondary" : "warning"}
                    onClick={() => requireTotp(entry.id)}
                    disabled={entry.requiredActions.includes("CONFIGURE_TOTP")}
                  >
                    {entry.requiredActions.includes("CONFIGURE_TOTP") ? "OTP deja requis" : "Exiger OTP"}
                  </button>
                  {roles.map((role) => {
                    const hasRole = entry.roles.includes(role.name);
                    return (
                      <button
                        className={hasRole ? "danger" : "secondary"}
                        key={role.id}
                        onClick={() => changeRole(entry.id, role.name, hasRole ? "remove" : "add")}
                      >
                        {hasRole ? `Retirer ${role.name}` : `Ajouter ${role.name}`}
                      </button>
                    );
                  })}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
