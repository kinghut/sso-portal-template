# Integration Guide

This guide explains how to reuse the SSO stack with another application.

## 1. Create or adapt a Keycloak client

For a browser application, create a public client with Authorization Code + PKCE.

Required settings:

- Valid redirect URI: your application callback URL.
- Web origins: your application origin.
- Client authentication: disabled for public clients.
- PKCE: S256.

For a backend API, use JWT validation against the Keycloak issuer and JWKS endpoint.

## 2. Add roles

Create realm roles that match your application needs, for example:

```text
user
admin
editor
auditor
```

Assign these roles to users or groups in Keycloak.

## 3. Protect frontend routes

Frontend applications should redirect unauthenticated users to Keycloak and use the access token when calling protected APIs.

Recommended flow:

```text
Application -> Keycloak authorization endpoint -> callback -> token endpoint -> API calls
```

## 4. Protect backend routes

Every protected backend endpoint should:

- require `Authorization: Bearer <token>`;
- validate the token signature;
- verify the issuer;
- read roles from the token;
- reject requests without the required role.

## 5. Protect legacy applications

If an application cannot implement OIDC directly, put oauth2-proxy in front of it.

Required values:

```text
OAUTH2_PROXY_ISSUER_URL
OAUTH2_PROXY_CLIENT_ID
OAUTH2_PROXY_CLIENT_SECRET
OAUTH2_PROXY_COOKIE_SECRET
OAUTH2_PROXY_REDIRECT_URL
OAUTH2_PROXY_UPSTREAM
```

The protected app can read identity headers passed by oauth2-proxy.

## 6. Add the application to the portal

Add the service in `apps/api/app/main.py` or through the admin service endpoint.

Each service has:

- `id`
- `name`
- `url`
- `description`
- `category`
- `status`
- `required_roles`
- `protected`

The portal shows the service only when the connected user has one of the required roles.
