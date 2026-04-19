from hateoas.adapters.base import IHypermediaAdapter
from hateoas.adapters.hydra import HydraAdapter
from hateoas.core.rels import RelRegistry
from hateoas.core.resource import ClassRef, Field, Link, Operation, Resource
from hateoas.core.types import JSONValue

__all__ = [
    "ClassRef",
    "Field",
    "HydraAdapter",
    "IHypermediaAdapter",
    "JSONValue",
    "Link",
    "Operation",
    "RelRegistry",
    "Resource",
]
__version__ = "0.0.1"
