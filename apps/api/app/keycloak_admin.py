import httpx

from .config import settings


def keycloak_base_url() -> str:
    return settings.keycloak_internal_issuer.split("/realms/")[0]


def admin_token() -> str:
    response = httpx.post(
        f"{keycloak_base_url()}/realms/master/protocol/openid-connect/token",
        data={
            "client_id": "admin-cli",
            "grant_type": "password",
            "username": settings.keycloak_admin_username,
            "password": settings.keycloak_admin_password,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def admin_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token()}"}


def realm_roles() -> list[dict]:
    response = httpx.get(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/roles",
        headers=admin_headers(),
        timeout=10,
    )
    response.raise_for_status()
    roles = response.json()
    return [
        {"id": role["id"], "name": role["name"]}
        for role in roles
        if not role["name"].startswith("default-") and role["name"] not in {"offline_access", "uma_authorization"}
    ]


def role_by_name(role_name: str) -> dict:
    response = httpx.get(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/roles/{role_name}",
        headers=admin_headers(),
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def list_users() -> list[dict]:
    headers = admin_headers()
    response = httpx.get(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users",
        headers=headers,
        params={"max": 100},
        timeout=10,
    )
    response.raise_for_status()
    users = response.json()
    result = []
    for user in users:
        roles_response = httpx.get(
            f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users/{user['id']}/role-mappings/realm",
            headers=headers,
            timeout=10,
        )
        roles_response.raise_for_status()
        roles = sorted(role["name"] for role in roles_response.json())
        result.append(
            {
                "id": user["id"],
                "username": user.get("username"),
                "email": user.get("email"),
                "firstName": user.get("firstName"),
                "lastName": user.get("lastName"),
                "enabled": user.get("enabled", False),
                "emailVerified": user.get("emailVerified", False),
                "requiredActions": user.get("requiredActions") or [],
                "roles": roles,
            }
        )
    return result


def add_realm_role(user_id: str, role_name: str) -> None:
    role = role_by_name(role_name)
    response = httpx.post(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users/{user_id}/role-mappings/realm",
        headers=admin_headers(),
        json=[role],
        timeout=10,
    )
    response.raise_for_status()


def remove_realm_role(user_id: str, role_name: str) -> None:
    role = role_by_name(role_name)
    response = httpx.request(
        "DELETE",
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users/{user_id}/role-mappings/realm",
        headers=admin_headers(),
        json=[role],
        timeout=10,
    )
    response.raise_for_status()


def require_totp(user_id: str) -> None:
    headers = admin_headers()
    response = httpx.get(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users/{user_id}",
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
    user = response.json()
    required_actions = set(user.get("requiredActions") or [])
    required_actions.add("CONFIGURE_TOTP")
    user["requiredActions"] = sorted(required_actions)
    update_response = httpx.put(
        f"{keycloak_base_url()}/admin/realms/{settings.keycloak_realm}/users/{user_id}",
        headers=headers,
        json=user,
        timeout=10,
    )
    update_response.raise_for_status()
