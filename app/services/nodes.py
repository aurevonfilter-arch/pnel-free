"""
لایه اتصال به نودهای واقعی.

هیچ API خیالی اینجا وجود ندارد. هر نوع پنل نود (مثلاً یک پنل مدیریت VPN مشخص)
باید یک Adapter واقعی ثبت کند که متد create_client را پیاده‌سازی کند.
تا وقتی Adapter ثبت نشده، ساخت کانفیگ با خطای صریح متوقف می‌شود و
هیچ موفقیت ساختگی گزارش نمی‌شود.
"""
from dataclasses import dataclass
from typing import Protocol


class NodeNotConfigured(RuntimeError):
    pass


@dataclass
class ClientSpec:
    name: str
    traffic_gb: int
    duration_days: int
    device_limit: int


@dataclass
class CreatedClient:
    external_id: str
    share_link: str


class NodeAdapter(Protocol):
    protocol_name: str

    def create_client(self, node_host: str, node_port: int, spec: ClientSpec) -> CreatedClient: ...
    def revoke_client(self, node_host: str, node_port: int, external_id: str) -> None: ...


_ADAPTERS: dict[str, NodeAdapter] = {}


def register_adapter(panel_type: str, adapter: NodeAdapter) -> None:
    _ADAPTERS[panel_type] = adapter


def get_adapter(panel_type: str) -> NodeAdapter:
    adapter = _ADAPTERS.get(panel_type)
    if adapter is None:
        raise NodeNotConfigured(
            f"Adapter برای نوع نود «{panel_type}» ثبت نشده است. "
            "قبل از فروش، Adapter واقعی آن را پیاده‌سازی و ثبت کنید."
        )
    return adapter
