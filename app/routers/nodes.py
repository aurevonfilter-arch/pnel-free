from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_roles
from app.models import AuditLog, Node, User
from app.tenancy import get_scoped, scoped

router = APIRouter(prefix="/api/nodes", tags=["nodes"])

PROTOCOLS = {"vless", "vmess", "trojan", "ss"}


class NodeIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    country_code: str = Field(min_length=2, max_length=2)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(ge=1, le=65535)
    protocol: str
    capacity: int = Field(default=0, ge=0)
    notes: str = ""


class NodeOut(NodeIn):
    id: str
    is_active: bool
    used: int


def _out(n: Node) -> NodeOut:
    return NodeOut(
        id=n.id, name=n.name, country_code=n.country_code.upper(), host=n.host, port=n.port,
        protocol=n.protocol, capacity=n.capacity, notes=n.notes, is_active=n.is_active, used=n.used,
    )


@router.get("", response_model=list[NodeOut])
def list_nodes(user: User = Depends(require_roles("owner", "admin")), db: Session = Depends(get_db)):
    rows = db.scalars(scoped(db, Node, user.tenant_id)).all()
    return [_out(n) for n in rows]


@router.post("", response_model=NodeOut, status_code=201)
def create_node(
    body: NodeIn, user: User = Depends(require_roles("owner", "admin")), db: Session = Depends(get_db)
):
    if body.protocol not in PROTOCOLS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "پروتکل نامعتبر است")
    node = Node(
        tenant_id=user.tenant_id, name=body.name, country_code=body.country_code.upper(),
        host=body.host, port=body.port, protocol=body.protocol,
        capacity=body.capacity, notes=body.notes,
    )
    db.add(node)
    db.add(AuditLog(tenant_id=user.tenant_id, actor_id=user.id, action="node.create", target=node.id))
    db.commit()
    return _out(node)


@router.patch("/{node_id}/active")
def set_active(
    node_id: str, active: bool, user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    node = get_scoped(db, Node, user.tenant_id, node_id)
    if not node:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "نود یافت نشد")
    node.is_active = active
    db.add(AuditLog(
        tenant_id=user.tenant_id, actor_id=user.id,
        action="node.enable" if active else "node.disable", target=node.id,
    ))
    db.commit()
    return {"ok": True, "is_active": node.is_active}


@router.delete("/{node_id}", status_code=204)
def delete_node(
    node_id: str, user: User = Depends(require_roles("owner")), db: Session = Depends(get_db)
):
    node = get_scoped(db, Node, user.tenant_id, node_id)
    if not node:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "نود یافت نشد")
    db.delete(node)
    db.add(AuditLog(tenant_id=user.tenant_id, actor_id=user.id, action="node.delete", target=node_id))
    db.commit()
