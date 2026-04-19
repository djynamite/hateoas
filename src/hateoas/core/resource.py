from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Never

if TYPE_CHECKING:
    from collections.abc import Mapping

    from hateoas.core.types import JSONValue

EMPTY_MAP: Mapping[str, Never] = MappingProxyType({})


@dataclass(frozen=True, slots=True)
class ClassRef:
    name: str
    iri: str | None = None


@dataclass(frozen=True, slots=True)
class Link:
    rel: tuple[str, ...]
    href: str
    title: str | None = None
    type: str | None = None


@dataclass(frozen=True, slots=True)
class Field:
    name: str
    type: str = "text"
    required: bool = False
    readable: bool = True
    writable: bool = True
    title: str | None = None
    description: str | None = None
    value: JSONValue = None
    range: str | None = None
    extensions: Mapping[str, JSONValue] = field(default_factory=lambda: EMPTY_MAP)


@dataclass(frozen=True, slots=True)
class Operation:
    name: str
    method: str
    href: str
    classes: tuple[ClassRef, ...] = ()
    input_fields: tuple[Field, ...] = ()
    output_fields: tuple[Field, ...] = ()
    input_class: ClassRef | None = None
    output_class: ClassRef | None = None
    title: str | None = None
    content_type: str = "application/json"


@dataclass(frozen=True, slots=True)
class Resource:
    iri: str
    classes: tuple[ClassRef, ...] = ()
    properties: Mapping[str, JSONValue] = field(default_factory=lambda: EMPTY_MAP)
    links: tuple[Link, ...] = ()
    operations: tuple[Operation, ...] = ()
    embedded: Mapping[str, Resource | tuple[Resource, ...]] = field(
        default_factory=lambda: EMPTY_MAP
    )
