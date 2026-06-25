# Cyber Lab SSO Template

Template SSO/OIDC local pour brancher plusieurs applications sur une authentification centralisee.

Le projet fournit une base reutilisable avec Keycloak, Next.js, FastAPI, PostgreSQL, RBAC, MFA/OTP, audit logs et oauth2-proxy pour proteger une application legacy.

> Ce projet est pret pour un usage de developpement, de lab ou de preuve de concept. Pour une production, voir la section `Production hardening`.

## Fonctionnalites

- SSO avec Keycloak et OpenID Connect.
- Connexion frontend avec Authorization Code + PKCE.
- MFA/OTP configure dans Keycloak.
- RBAC base sur les roles Keycloak.
- Backend FastAPI qui valide les tokens JWT.
- Base PostgreSQL pour les services et les evenements d'audit.
- Interface admin pour consulter les logs et gerer les roles utilisateur.
- Protection d'une application non-OIDC avec oauth2-proxy.
- Fichiers Docker pour lancer toute la stack localement.

## Architecture

```mermaid
flowchart TB
    U[Utilisateur / Navigateur]

    subgraph P[Couche presentation]
        FE[Portail web Next.js]
    end

    subgraph I[Couche identite]
        KC[Keycloak<br/>OIDC, SSO, MFA/OTP, roles]
    end

    subgraph B[Couche backend]
        API[API FastAPI<br/>Validation JWT, RBAC, admin]
    end

    subgraph D[Couche donnees et supervision]
        DB[(PostgreSQL)]
        LOG[Audit logs JSON]
    end

    subgraph S[Services proteges]
        PROXY[oauth2-proxy]
        LEGACY[Application legacy exemple]
    end

    U --> FE
    FE -->|Connexion OIDC| KC
    KC -->|Session SSO et token JWT| FE
    FE -->|Appels API avec token| API
    API -->|Validation token et roles| KC
    API -->|Données portail| DB
    API -->|Evenements audit| LOG
    FE -->|Ouvrir service legacy| PROXY
    PROXY -->|Verifier session SSO| KC
    PROXY -->|Acces autorise| LEGACY
```

## Structure du projet

```text
sso-portal/
├── apps/
│   ├── api/              # Backend FastAPI
│   └── frontend/         # Portail Next.js
├── infra/
│   └── keycloak/         # Realm Keycloak importe au demarrage
├── legacy-app/           # Exemple d'application protegee par oauth2-proxy
├── logs/                 # Audit logs locaux, non versionnes
├── docker-compose.yml    # Stack locale complete
├── .env.example          # Configuration a copier vers .env
├── SECURITY.md           # Notes de securite
└── README.md
```

Les dossiers `local-idp/`, `mock-services/` et l'ancien prototype Express peuvent rester comme reference historique, mais la stack recommandee pour GitHub est celle decrite ci-dessus.

## Demarrage rapide

```bash
cp .env.example .env
docker compose up -d --build
```

Ouvrir ensuite le portail web :

```text
http://localhost:3000
```

Comptes de demonstration importes dans Keycloak :

```text
admin@example.com / admin
demo@example.com  / demo
```

Au premier login, Keycloak peut demander la configuration d'un OTP/TOTP. Utiliser Aegis, FreeOTP, Google Authenticator, 1Password, Bitwarden ou une application equivalente.

Console Keycloak :

```text
http://localhost:8080
```

Le compte admin Keycloak est defini par les variables :

```text
KEYCLOAK_ADMIN_USERNAME
KEYCLOAK_ADMIN_PASSWORD
```

Important : ces identifiants bootstrap ne sont appliques que lors de la premiere creation de Keycloak. Si Keycloak existe deja, changer `.env` ne reset pas le mot de passe admin.

## Rendre le template propre pour un nouveau projet

1. Copier `.env.example` vers `.env`.
2. Remplacer tous les secrets de demonstration.
3. Modifier le nom du realm si necessaire.
4. Adapter les URLs publiques du frontend, de l'API et de Keycloak.
5. Modifier les clients OIDC dans `infra/keycloak/realm-export.json`.
6. Adapter les roles Keycloak et les roles requis par service.
7. Ajouter ou retirer les services visibles dans `apps/api/app/main.py`.
8. Lancer `docker compose up -d --build`.

## Brancher une application Next.js

Utiliser un client public Keycloak avec PKCE. Cote navigateur, l'application doit :

- rediriger vers l'endpoint d'autorisation Keycloak ;
- echanger le code OIDC contre un token ;
- envoyer le token JWT a l'API avec `Authorization: Bearer <token>` ;
- verifier les roles pour afficher les zones autorisees.

Variables utiles :

```text
NEXT_PUBLIC_KEYCLOAK_ISSUER
NEXT_PUBLIC_KEYCLOAK_CLIENT_ID
NEXT_PUBLIC_REDIRECT_URI
NEXT_PUBLIC_API_URL
```

## Brancher une API backend

L'API doit valider les tokens JWT emis par Keycloak :

- verification de la signature via JWKS ;
- verification de l'issuer ;
- lecture des roles dans `realm_access.roles` ;
- application des regles RBAC endpoint par endpoint.

Variables utiles :

```text
KEYCLOAK_ISSUER
KEYCLOAK_INTERNAL_ISSUER
KEYCLOAK_API_CLIENT_ID
KEYCLOAK_REALM
```

## Proteger une application legacy

Pour une application qui ne sait pas faire OIDC elle-meme, utiliser `oauth2-proxy`.

Flux :

```text
Navigateur -> oauth2-proxy -> Keycloak -> oauth2-proxy -> application legacy
```

Variables utiles :

```text
OAUTH2_PROXY_ISSUER_URL
OAUTH2_PROXY_CLIENT_ID
OAUTH2_PROXY_CLIENT_SECRET
OAUTH2_PROXY_COOKIE_SECRET
OAUTH2_PROXY_REDIRECT_URL
OAUTH2_PROXY_UPSTREAM
```

L'application legacy recoit ensuite l'identite via des headers transmis par oauth2-proxy, par exemple `X-Auth-Request-User` et `X-Auth-Request-Email`.

## RBAC

Les roles du template sont definis dans Keycloak :

```text
user
admin
web
api
blue-team
```

Le backend expose notamment :

```text
GET    /me
GET    /services
GET    /admin/services
POST   /admin/services
GET    /admin/audit
GET    /admin/users
GET    /admin/roles
POST   /admin/users/{user_id}/roles/{role_name}
DELETE /admin/users/{user_id}/roles/{role_name}
POST   /admin/users/{user_id}/require-totp
```

Le portail affiche les services selon les roles de l'utilisateur. Les fonctions d'administration sont reservees au role `admin`.

## Audit logs

Les evenements de securite sont ecrits dans PostgreSQL et dans un fichier JSON lines :

```text
logs/audit.log
```

Chaque evenement contient notamment :

- la date ;
- le type d'evenement ;
- la decision ;
- l'utilisateur ;
- la ressource ;
- les details utiles.

Ces logs sont volontairement simples pour etre repris plus tard par Wazuh, Filebeat, Vector ou un autre collecteur.

## Commandes utiles

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f frontend
docker compose logs -f keycloak
docker compose logs -f oauth2-proxy
docker compose up -d --build
docker compose down --remove-orphans
```

Si des anciens services apparaissent encore apres une modification :

```bash
docker compose up -d --build api frontend
```

## Production hardening

Avant d'utiliser ce template hors lab :

- activer HTTPS partout ;
- remplacer tous les mots de passe et secrets ;
- utiliser un stockage durable et sauvegarde pour PostgreSQL ;
- ne pas publier `.env` ;
- limiter CORS aux domaines reels ;
- configurer les audiences Keycloak ;
- durcir les durees de vie des tokens ;
- ajouter des migrations de base de donnees ;
- placer les services derriere un reverse proxy ;
- activer une supervision complete ;
- brancher les logs a Wazuh ou a un SIEM.

## Licence

Voir `LICENSE`.
