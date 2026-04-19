from hateoas.adapters.base import IHypermediaAdapter
from hateoas.adapters.hydra import HydraAdapter
from hateoas.core.rels import RelRegistry
from hateoas.core.resource import ClassRef, Field, Link, Operation, Resource

__all__ = [
    "ClassRef",
    "Field",
    "HydraAdapter",
    "IHypermediaAdapter",
    "Link",
    "Operation",
    "RelRegistry",
    "Resource",
]
__version__ = "0.0.1"
