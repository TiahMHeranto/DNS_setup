"""FastAPI endpoints for workstation domain mappings."""

import json
import os
import socket
from datetime import datetime
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from .host_config import mapping_values, normalize

app = FastAPI(title="DNS Setup")
DASHBOARD_PORT = int(os.getenv("DNS_SETUP_PORT", "8071"))
DASHBOARD = f"http://127.0.0.1:{DASHBOARD_PORT}"
ORIGINS = {DASHBOARD, f"http://localhost:{DASHBOARD_PORT}"}
HOSTS = {origin.removeprefix("http://") for origin in ORIGINS}
SOCKET = os.getenv("DNS_SETUP_SOCKET", "/run/dns-setup/host.sock")
CONTROL_SOCKET = os.getenv("DNS_SETUP_CONTROL_SOCKET", "/run/dns-setup/control.sock")


class MappingInput(BaseModel):
    domain: str = Field(min_length=1, max_length=253)
    port: int = Field(strict=True, ge=1, le=65535)
    active: bool = Field(default=True, strict=True)
    ssl: bool = Field(default=False, strict=True)


class MappingEdit(BaseModel):
    domain: str | None = Field(default=None, min_length=1, max_length=253)
    port: int | None = Field(default=None, strict=True, ge=1, le=65535)
    active: bool | None = Field(default=None, strict=True)
    ssl: bool | None = Field(default=None, strict=True)


class Mapping(BaseModel):
    id: UUID
    domain: str
    port: int
    created_at: datetime
    active: bool = True
    ssl: bool = False


class ServiceInput(BaseModel):
    enabled: bool = Field(strict=True)


class ServiceState(ServiceInput):
    domains: list[Mapping]


def require_local(request: Request, *, write=False):
    if request.headers.get("host") not in HOSTS or (
        write and request.headers.get("origin") not in ORIGINS
    ):
        raise HTTPException(403, f"Open the dashboard at {DASHBOARD}.")


def companion_request(path, action, **fields):
    try:
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(5)
            connection.connect(path)
            # The user controls how long the password terminal remains open.
            if action not in {"list", "service-status"}:
                connection.settimeout(None)
            connection.sendall(json.dumps({"action": action, **fields}).encode() + b"\n")
            with connection.makefile("rb") as stream:
                result = json.loads(stream.readline())
    except (OSError, ValueError) as error:
        raise HTTPException(
            503, "Cannot reach the host companion. Start it from your desktop session and try again."
        ) from error
    if "error" in result:
        raise HTTPException(409, result["error"])
    return result


def service_status():
    return companion_request(CONTROL_SOCKET, "service-status")


def host_request(action, **fields):
    if not service_status()["enabled"]:
        raise HTTPException(409, "Turn on the DNS service before updating domains.")
    return companion_request(SOCKET, action, **fields)["domains"]


def validated(domain, port):
    try:
        domain, port = normalize(domain, port)
        if port == DASHBOARD_PORT:
            raise ValueError(f"Port {port} is reserved for the dashboard.")
        return domain, port
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def get_mapping(domain_id):
    for item in service_status()["domains"]:
        if item["id"] == str(domain_id):
            return item
    raise HTTPException(404, "Domain not found.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/service", response_model=ServiceState)
def get_service(request: Request):
    require_local(request)
    return service_status()


@app.put("/service", response_model=ServiceState)
def set_service(payload: ServiceInput, request: Request):
    require_local(request, write=True)
    return companion_request(CONTROL_SOCKET, "set-service", enabled=payload.enabled)


@app.get("/domains", response_model=list[Mapping])
def domains(request: Request):
    require_local(request)
    return service_status()["domains"]


@app.post("/domains", response_model=list[Mapping], status_code=201)
def add(payload: MappingInput, request: Request):
    require_local(request, write=True)
    domain, port = validated(payload.domain, payload.port)
    return host_request("add", domain=domain, port=port, active=payload.active, ssl=payload.ssl)


@app.patch("/domains/{domain_id}", response_model=list[Mapping])
def edit(domain_id: UUID, payload: MappingEdit, request: Request):
    require_local(request, write=True)
    current = mapping_values(get_mapping(domain_id))
    updated = {**current, **payload.model_dump(exclude_none=True)}
    updated["domain"], updated["port"] = validated(updated["domain"], updated["port"])
    return host_request("edit", id=str(domain_id), previous=current, **updated)


@app.delete("/domains/{domain_id}", response_model=list[Mapping])
def delete(domain_id: UUID, request: Request):
    require_local(request, write=True)
    current = get_mapping(domain_id)
    return host_request("delete", id=str(domain_id), previous=mapping_values(current))
