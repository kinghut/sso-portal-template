const issuer = process.env.NEXT_PUBLIC_KEYCLOAK_ISSUER || "http://localhost:8080/realms/cyber-lab";
const clientId = process.env.NEXT_PUBLIC_KEYCLOAK_CLIENT_ID || "portal-frontend";
const redirectUri = process.env.NEXT_PUBLIC_REDIRECT_URI || "http://localhost:3000";

function base64Url(bytes: ArrayBuffer) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

function randomString() {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  return base64Url(bytes.buffer);
}

async function challenge(verifier: string) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  return base64Url(digest);
}

export async function login() {
  const verifier = randomString();
  const state = randomString();
  sessionStorage.setItem("pkce_verifier", verifier);
  sessionStorage.setItem("oidc_state", state);
  const url = new URL(`${issuer}/protocol/openid-connect/auth`);
  url.searchParams.set("client_id", clientId);
  url.searchParams.set("redirect_uri", redirectUri);
  url.searchParams.set("response_type", "code");
  url.searchParams.set("scope", "openid profile email");
  url.searchParams.set("state", state);
  url.searchParams.set("code_challenge", await challenge(verifier));
  url.searchParams.set("code_challenge_method", "S256");
  window.location.href = url.toString();
}

export async function exchangeCode(code: string, state: string) {
  const expectedState = sessionStorage.getItem("oidc_state");
  const verifier = sessionStorage.getItem("pkce_verifier");
  if (!expectedState || expectedState !== state || !verifier) {
    throw new Error("Invalid OIDC state");
  }

  const body = new URLSearchParams();
  body.set("grant_type", "authorization_code");
  body.set("client_id", clientId);
  body.set("redirect_uri", redirectUri);
  body.set("code", code);
  body.set("code_verifier", verifier);

  const response = await fetch(`${issuer}/protocol/openid-connect/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body
  });
  if (!response.ok) throw new Error("Token exchange failed");
  const tokenSet = await response.json();
  localStorage.setItem("access_token", tokenSet.access_token);
  localStorage.setItem("id_token", tokenSet.id_token);
  sessionStorage.removeItem("pkce_verifier");
  sessionStorage.removeItem("oidc_state");
}

export function token() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function logout() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("id_token");
  window.location.href = `${issuer}/protocol/openid-connect/logout?client_id=${clientId}&post_logout_redirect_uri=${encodeURIComponent(redirectUri)}`;
}
