from pydantic import BaseModel


class ServiceOut(BaseModel):
    id: str
    name: str
    url: str
    description: str
    category: str
    status: str
    required_roles: list[str]
    protected: bool

    class Config:
        from_attributes = True


class ServiceIn(BaseModel):
    id: str
    name: str
    url: str
    description: str
    category: str = "Service"
    status: str = "active"
    required_roles: list[str] = ["user"]
    protected: bool = False


class MeOut(BaseModel):
    sub: str
    email: str | None = None
    name: str | None = None
    roles: list[str]
