"""Публичный API пакета autopartsLab1."""

# --- ЛР1 ---
from .part import Part
from .dto import ShortPartDTO
from .observer import LiveProjection, Refresher, EventBus
from .projections import ShortPart
from .parsers import PartParser
from .partmanager import PartManager
from .supplier import Supplier
from .purchase import Purchase

# --- ЛР2 ---
from .repositories import (
    PartRepository,
    Serializer,
    SerializerRegistry,
    JsonSerializer,
    YamlSerializer,
    PartRepFile,
    PartRepJSON,
    PartRepYAML,
    DBConnection,
    PartRepDB,
    PartRepDBAdapter,
    PartRepositoryDecorator,
    FilterSortDecorator, CompositePartRepository,
    SupplierRepDB, SupplierRepDBAdapter,
    PurchaseRepDB, PurchaseRepDBAdapter,
)

__all__ = [
    # ЛР1
    "Part", "ShortPartDTO", "LiveProjection", "Refresher",
    "ShortPart", "PartParser", "PartManager",
    # ЛР2
    "PartRepository", "Serializer", "SerializerRegistry",
    "JsonSerializer", "YamlSerializer",
    "PartRepFile", "PartRepJSON", "PartRepYAML",
    "DBConnection", "PartRepDB", "PartRepDBAdapter",
    "PartRepositoryDecorator", "FilterSortDecorator", "CompositePartRepository",
    "EventBus",
    "SupplierRepDBAdapter", "Supplier", "SupplierRepDB",
    "PurchaseRepDBAdapter", "PurchaseRepDB", "Purchase"
]

__version__ = "0.4.0"