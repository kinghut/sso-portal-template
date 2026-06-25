from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://portal:portal@postgres:5432/portal"
    keycloak_issuer: str = "http://localhost:8080/realms/cyber-lab"
    keycloak_internal_issuer: str = "http://keycloak:8080/realms/cyber-lab"
    keycloak_client_id: str = "portal-api"
    keycloak_realm: str = "cyber-lab"
    keycloak_admin_username: str = "admin"
    keycloak_admin_password: str = "admin"
    audit_log_path: str = "/logs/audit.log"


settings = Settings()
