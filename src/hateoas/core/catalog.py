""" API-level vocabulary catalog.

A :class:`Catalog` aggregates every resource class an API exposes, along
with the properties and operations each class supports. Adapters render
the catalog into format-specific discovery documents — Hydra turns it
into ``hydra:ApiDocumentation`` with ``hydra:supportedClass`` entries;
Siren/HAL adapters typically inline the same data per-resource and can
ignore the aggregated form.

"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from hateoas.core.resource import ClassRef, Field as ResourceField, Operation


@dataclass(frozen=True, slots=True)
class ClassDescriptor:
    """ A single class's contribution to an API vocabulary.

    :param classes: The class identity (one or more ClassRefs). The first
        entry is the canonical identifier; additional entries allow mapping
        into external vocabularies like schema.org.
    :param supported_properties: Fields the class exposes; each describes a
        property's name, type, and whether it's readable/writable/required.
    :param supported_operations: Operations available against instances of
        this class, carrying method, href, and input/output field shapes.

    """

    classes: tuple[ClassRef, ...]
    supported_properties: tuple[ResourceField, ...] = ()
    supported_operations: tuple[Operation, ...] = ()


@dataclass(frozen=True, slots=True)
class Catalog:
    """ A collection of class descriptors forming an API's discovery document.

    :param iri: The URL at which this catalog is served.
    :param classes: The class descriptors this catalog describes.

    """

    iri: str
    classes: tuple[ClassDescriptor, ...] = ()
