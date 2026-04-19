from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeGuard

from beckon import register
from zope.interface import implementer

from hateoas.adapters.base import HypermediaAdapter, IHypermediaAdapter
from hateoas.core.resource import ClassRef, Link, Operation, Resource

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


DEFAULT_CONTEXT_KEY = "@context"
DEFAULT_ID_KEY = "@id"
DEFAULT_TYPE_KEY = "@type"
DEFAULT_OPERATION_KEY = "operation"
DEFAULT_TARGET_KEY = "target"
DEFAULT_METHOD_KEY = "hydra:method"
DEFAULT_TITLE_KEY = "hydra:title"
DEFAULT_EXPECTS_KEY = "hydra:expects"
DEFAULT_RETURNS_KEY = "hydra:returns"

OPERATION_TYPE = "hydra:Operation"

RESERVED_KEYS = frozenset(
    {
        DEFAULT_CONTEXT_KEY,
        DEFAULT_ID_KEY,
        DEFAULT_TYPE_KEY,
        DEFAULT_OPERATION_KEY,
    }
)


def is_link_ref(value: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(value, dict) and set(value.keys()) == {DEFAULT_ID_KEY}


def is_embedded_single(value: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(value, dict) and DEFAULT_ID_KEY in value


def is_embedded_collection(value: object) -> TypeGuard[list[dict[str, Any]]]:
    if not isinstance(value, list) or not value:
        return False

    return all(isinstance(item, dict) and DEFAULT_ID_KEY in item for item in value)


@implementer(IHypermediaAdapter.interface)
class HydraAdapter(HypermediaAdapter):
    CONTENT_TYPE = "application/ld+json"

    def __init__(self, context_url: str = "/api/context") -> None:
        self.context_url = context_url

    @staticmethod
    def render_type(classes: Sequence[ClassRef]) -> str | list[str]:
        if len(classes) == 1:
            return classes[0].name

        return [c.name for c in classes]

    @staticmethod
    def render_links(links: Sequence[Link]) -> dict[str, Any]:
        rendered: dict[str, Any] = {}

        for link in links:
            if "self" in link.rel:
                continue

            for rel in link.rel:
                rendered[rel] = {DEFAULT_ID_KEY: link.href}

        return rendered

    def render_embedded(
        self,
        embedded: Mapping[str, Resource | tuple[Resource, ...]],
    ) -> dict[str, Any]:
        rendered: dict[str, Any] = {}

        for rel, value in embedded.items():
            if isinstance(value, tuple):
                rendered[rel] = [self.render(r) for r in value]
                continue

            rendered[rel] = self.render(value)

        return rendered

    @staticmethod
    def render_operation(op: Operation, self_iri: str) -> dict[str, Any]:
        rendered: dict[str, Any] = {
            DEFAULT_TYPE_KEY: OPERATION_TYPE,
            DEFAULT_METHOD_KEY: op.method,
        }

        if op.title is not None:
            rendered[DEFAULT_TITLE_KEY] = op.title

        if op.href != self_iri:
            rendered[DEFAULT_TARGET_KEY] = op.href

        if op.input_class is not None:
            rendered[DEFAULT_EXPECTS_KEY] = op.input_class.name

        if op.output_class is not None:
            rendered[DEFAULT_RETURNS_KEY] = op.output_class.name

        return rendered

    def render(self, resource: Resource) -> dict[str, Any]:
        doc: dict[str, Any] = {
            DEFAULT_CONTEXT_KEY: self.context_url,
            DEFAULT_ID_KEY: resource.iri,
        }

        if resource.classes:
            doc[DEFAULT_TYPE_KEY] = self.render_type(resource.classes)

        for key, value in resource.properties.items():
            doc[key] = value

        doc.update(self.render_links(resource.links))
        doc.update(self.render_embedded(resource.embedded))

        if resource.operations:
            doc[DEFAULT_OPERATION_KEY] = [
                self.render_operation(op, resource.iri) for op in resource.operations
            ]

        return doc

    @staticmethod
    def class_at(op: dict[str, Any], key: str) -> ClassRef | None:
        if key not in op:
            return None

        return ClassRef(name=op[key])

    @staticmethod
    def parse_classes(raw: object) -> tuple[ClassRef, ...]:
        if raw is None:
            return ()

        if isinstance(raw, str):
            return (ClassRef(name=raw),)

        if isinstance(raw, list):
            return tuple(ClassRef(name=name) for name in raw if isinstance(name, str))

        raise TypeError(f"@type must be str, list[str], or None; got {type(raw).__name__}")

    @staticmethod
    def parse_operation(op: dict[str, Any], self_iri: str) -> Operation:
        method: str = op[DEFAULT_METHOD_KEY]
        title: str | None = op.get(DEFAULT_TITLE_KEY)

        name = method.lower()
        if title is not None:
            name = title

        return Operation(
            name=name,
            method=method,
            href=op.get(DEFAULT_TARGET_KEY, self_iri),
            title=title,
            input_class=HydraAdapter.class_at(op, DEFAULT_EXPECTS_KEY),
            output_class=HydraAdapter.class_at(op, DEFAULT_RETURNS_KEY),
        )

    def partition_payload(
        self,
        document: dict[str, Any],
    ) -> tuple[
        dict[str, Any],
        list[Link],
        dict[str, Resource | tuple[Resource, ...]],
    ]:
        properties: dict[str, Any] = {}
        links: list[Link] = []
        embedded: dict[str, Resource | tuple[Resource, ...]] = {}

        for key, value in document.items():
            if key in RESERVED_KEYS:
                continue

            if is_link_ref(value):
                links.append(Link(rel=(key,), href=value[DEFAULT_ID_KEY]))
                continue

            if is_embedded_single(value):
                embedded[key] = self.parse(value)
                continue

            if is_embedded_collection(value):
                embedded[key] = tuple(self.parse(item) for item in value)
                continue

            properties[key] = value

        return properties, links, embedded

    def parse(self, document: dict[str, Any]) -> Resource:
        iri = document[DEFAULT_ID_KEY]

        properties, links, embedded = self.partition_payload(document)

        operations = tuple(
            self.parse_operation(op, iri) for op in document.get(DEFAULT_OPERATION_KEY, [])
        )

        return Resource(
            iri=iri,
            classes=self.parse_classes(document.get(DEFAULT_TYPE_KEY)),
            properties=properties,
            links=tuple(links),
            operations=operations,
            embedded=embedded,
        )


register(IHypermediaAdapter, HydraAdapter, name=HydraAdapter.get_content_type())
