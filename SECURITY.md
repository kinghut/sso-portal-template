# Security Policy

This repository is a development template for SSO/OIDC integration. It is not hardened as a production identity platform by default.

## Do not commit secrets

Never commit:

- `.env`
- real client secrets
- real database passwords
- private keys
- production realm exports containing sensitive data
- live audit logs

Use `.env.example` as documentation only, then create a local `.env` file with project-specific values.

## Minimum production checklist

- Use HTTPS for Keycloak, the frontend, APIs, and protected services.
- Replace all demo passwords and cookie secrets.
- Restrict redirect URIs and web origins in Keycloak.
- Configure token audiences and lifetimes deliberately.
- Restrict CORS to trusted origins.
- Store PostgreSQL data on a durable encrypted volume.
- Back up Keycloak and PostgreSQL.
- Send audit logs to a real collector such as Wazuh, Vector, Filebeat, or a SIEM.
- Run containers as non-root where possible.
- Put public services behind a reverse proxy or ingress.

## Reporting issues

If this repository is published publicly, use GitHub issues for non-sensitive bugs.
For sensitive vulnerabilities, use GitHub private vulnerability reporting if enabled.
