from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeGuard

from beckon import register
from zope.interface import implementer

from hateoas.adapters.base import HypermediaAdapter, IHypermediaAdapter
from hateoas.core.catalog import Catalog, ClassDescriptor
from hateoas.core.resource import ClassRef, Field, Link, Operation, Resource
from hateoas.core.types import JSONValue

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


DEFAULT_CONTEXT_KEY = "@context"
DEFAULT_ID_KEY = "@id"
DEFAULT_TYPE_KEY = "@type"
DEFAULT_OPERATION_KEY = "operation"
DEFAULT_TARGET_KEY = "target"
DEFAULT_METHOD_KEY = "hydra:method"
DEFAULT_TITLE_KEY = "hydra:title"
DEFAULT_DESCRIPTION_KEY = "hydra:description"
DEFAULT_EXPECTS_KEY = "hydra:expects"
DEFAULT_RETURNS_KEY = "hydra:returns"
DEFAULT_SUPPORTED_PROPERTY_KEY = "hydra:supportedProperty"
DEFAULT_PROPERTY_KEY = "hydra:property"
DEFAULT_REQUIRED_KEY = "hydra:required"
DEFAULT_READABLE_KEY = "hydra:readable"
DEFAULT_WRITABLE_KEY = "hydra:writable"
DEFAULT_RANGE_KEY = "rdfs:range"

OPERATION_TYPE = "hydra:Operation"
CLASS_TYPE = "hydra:Class"
SUPPORTED_PROPERTY_TYPE = "hydra:SupportedProperty"
API_DOCUMENTATION_TYPE = "hydra:ApiDocumentation"
DEFAULT_SUPPORTED_CLASS_KEY = "hydra:supportedClass"
DEFAULT_SUPPORTED_OPERATION_KEY = "hydra:supportedOperation"

HYDRA_NAMESPACE = "http://www.w3.org/ns/hydra/core#"
RDFS_NAMESPACE = "http://www.w3.org/2000/01/rdf-schema#"
HYDRA_PREFIX = "hydra:"
HYDRA_VOCABULARY: frozenset[str] = frozenset(
    {
        "Resource",
        "Class",
        "Collection",
        "ApiDocumentation",
        "Operation",
        "Link",
        "SupportedProperty",
        "IriTemplate",
        "Error",
        "CreateAction",
        "ReplaceAction",
        "DeleteAction",
        "AppendAction",
        "GetAction",
    }
)

RESERVED_KEYS = frozenset(
    {
        DEFAULT_CONTEXT_KEY,
        DEFAULT_ID_KEY,
        DEFAULT_TYPE_KEY,
        DEFAULT_OPERATION_KEY,
    }
)


def qualify_hydra_name(name: str) -> str:
    """ Prepend ``hydra:`` to bare Hydra vocabulary words.

    Names that already have a prefix separator (``:``), a path separator
    (``.`` or ``/``), or aren't in the Hydra vocabulary pass through
    unchanged. This lets users write domain names like ``"blog.Post"`` or
    external vocabulary references like ``"schema:Article"`` while
    well-known Hydra terms auto-qualify.

    """

    if ":" in name or "." in name or "/" in name:
        return name

    if name in HYDRA_VOCABULARY:
        return f"{HYDRA_PREFIX}{name}"

    return name


def is_link_ref(value: object) -> TypeGuard[dict[str, JSONValue]]:
    return isinstance(value, dict) and set(value.keys()) == {DEFAULT_ID_KEY}


def is_embedded_single(value: object) -> TypeGuard[dict[str, JSONValue]]:
    return isinstance(value, dict) and DEFAULT_ID_KEY in value


def is_embedded_collection(value: object) -> TypeGuard[list[dict[str, JSONValue]]]:
    if not isinstance(value, list) or not value:
        return False

    return all(isinstance(item, dict) and DEFAULT_ID_KEY in item for item in value)


@implementer(IHypermediaAdapter.interface)
class HydraAdapter(HypermediaAdapter):
    CONTENT_TYPE = "application/ld+json"

    def __init__(self, context_url: str = "/api/meta/") -> None:
        self.context_url = context_url

    def render_context(self) -> dict[str, JSONValue]:
        """ Return a JSON-LD context defining Hydra vocabulary terms. """

        return {
            DEFAULT_CONTEXT_KEY: {
                "hydra": HYDRA_NAMESPACE,
                "rdfs": RDFS_NAMESPACE,
                "Class": "hydra:Class",
                "Collection": "hydra:Collection",
                "Resource": "hydra:Resource",
                "Operation": "hydra:Operation",
                "Link": "hydra:Link",
                "SupportedProperty": "hydra:SupportedProperty",
                "IriTemplate": "hydra:IriTemplate",
                "Error": "hydra:Error",
                "ApiDocumentation": "hydra:ApiDocumentation",
                "CreateAction": "hydra:CreateAction",
                "ReplaceAction": "hydra:ReplaceAction",
                "DeleteAction": "hydra:DeleteAction",
                "supportedClass": "hydra:supportedClass",
                "supportedProperty": "hydra:supportedProperty",
                "supportedOperation": "hydra:supportedOperation",
                "member": "hydra:member",
                "totalItems": "hydra:totalItems",
            }
        }

    @staticmethod
    def render_type(classes: Sequence[ClassRef]) -> str | list[str]:
        if len(classes) == 1:
            return qualify_hydra_name(classes[0].name)

        return [qualify_hydra_name(c.name) for c in classes]

    @staticmethod
    def render_links(links: Sequence[Link]) -> dict[str, JSONValue]:
        rendered: dict[str, JSONValue] = {}

        for link in links:
            if "self" in link.rel:
                continue

            entry = {DEFAULT_ID_KEY: link.href}
            for rel in link.rel:
                existing = rendered.get(rel)
                if existing is None:
                    rendered[rel] = entry
                    continue

                if isinstance(existing, list):
                    existing.append(entry)
                    continue

                rendered[rel] = [existing, entry]

        return rendered

    def render_embedded(
        self,
        embedded: Mapping[str, Resource | tuple[Resource, ...]],
    ) -> dict[str, JSONValue]:
        rendered: dict[str, JSONValue] = {}

        for rel, value in embedded.items():
            if isinstance(value, tuple):
                rendered[rel] = [self.render(r) for r in value]
                continue

            rendered[rel] = self.render(value)

        return rendered

    @staticmethod
    def render_supported_property(f: Field) -> dict[str, JSONValue]:
        entry: dict[str, JSONValue] = {
            DEFAULT_TYPE_KEY: SUPPORTED_PROPERTY_TYPE,
            DEFAULT_PROPERTY_KEY: f.name,
            DEFAULT_REQUIRED_KEY: f.required,
            DEFAULT_READABLE_KEY: f.readable,
            DEFAULT_WRITABLE_KEY: f.writable,
        }

        if f.title is not None:
            entry[DEFAULT_TITLE_KEY] = f.title

        if f.description is not None:
            entry[DEFAULT_DESCRIPTION_KEY] = f.description

        if f.range is not None:
            entry[DEFAULT_RANGE_KEY] = f.range

        entry.update(f.extensions)

        return entry

    @classmethod
    def render_operation(cls, op: Operation, self_iri: str) -> dict[str, JSONValue]:
        rendered: dict[str, JSONValue] = {
            DEFAULT_TYPE_KEY: cls.render_operation_type(op),
            DEFAULT_METHOD_KEY: op.method,
        }

        if op.title is not None:
            rendered[DEFAULT_TITLE_KEY] = op.title

        if op.href != self_iri:
            rendered[DEFAULT_TARGET_KEY] = op.href

        rendered[DEFAULT_EXPECTS_KEY] = cls.render_expects(op)

        if rendered[DEFAULT_EXPECTS_KEY] is None:
            del rendered[DEFAULT_EXPECTS_KEY]

        returns = cls.render_returns(op)
        if returns is not None:
            rendered[DEFAULT_RETURNS_KEY] = returns

        return rendered

    @staticmethod
    def render_operation_type(op: Operation) -> str | list[str]:
        if not op.classes:
            return OPERATION_TYPE

        return [OPERATION_TYPE, *(qualify_hydra_name(c.name) for c in op.classes)]

    @classmethod
    def render_returns(cls, op: Operation) -> dict[str, JSONValue] | str | None:
        if op.output_fields:
            returns: dict[str, JSONValue] = {
                DEFAULT_TYPE_KEY: CLASS_TYPE,
                DEFAULT_SUPPORTED_PROPERTY_KEY: [
                    cls.render_supported_property(f) for f in op.output_fields
                ],
            }
            if op.output_class is not None:
                returns[DEFAULT_TITLE_KEY] = op.output_class.name

            return returns

        if op.output_class is not None:
            return op.output_class.name

        return None

    @classmethod
    def render_expects(cls, op: Operation) -> dict[str, JSONValue] | str | None:
        if op.input_fields:
            expects: dict[str, JSONValue] = {
                DEFAULT_TYPE_KEY: CLASS_TYPE,
                DEFAULT_SUPPORTED_PROPERTY_KEY: [
                    cls.render_supported_property(f) for f in op.input_fields
                ],
            }
            if op.input_class is not None:
                expects[DEFAULT_TITLE_KEY] = op.input_class.name

            return expects

        if op.input_class is not None:
            return op.input_class.name

        return None

    def render_catalog(self, catalog: Catalog) -> dict[str, JSONValue]:
        return {
            DEFAULT_CONTEXT_KEY: self.context_url,
            DEFAULT_ID_KEY: catalog.iri,
            DEFAULT_TYPE_KEY: API_DOCUMENTATION_TYPE,
            DEFAULT_SUPPORTED_CLASS_KEY: [
                self.render_supported_class(desc) for desc in catalog.classes
            ],
        }

    @classmethod
    def render_supported_class(cls, desc: ClassDescriptor) -> dict[str, JSONValue]:
        entry: dict[str, JSONValue] = {
            DEFAULT_TYPE_KEY: cls.render_supported_class_type(desc),
            DEFAULT_SUPPORTED_PROPERTY_KEY: [
                cls.render_supported_property(f) for f in desc.supported_properties
            ],
            DEFAULT_SUPPORTED_OPERATION_KEY: [
                cls.render_operation(op, desc.classes[0].name if desc.classes else "")
                for op in desc.supported_operations
            ],
        }

        if desc.classes:
            entry[DEFAULT_ID_KEY] = desc.classes[0].name

        return entry

    @staticmethod
    def render_supported_class_type(desc: ClassDescriptor) -> str | list[str]:
        if len(desc.classes) <= 1:
            return CLASS_TYPE

        return [CLASS_TYPE, *(qualify_hydra_name(c.name) for c in desc.classes[1:])]

    def render(self, resource: Resource) -> dict[str, JSONValue]:
        doc: dict[str, JSONValue] = {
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
    def class_at(op: dict[str, JSONValue], key: str) -> ClassRef | None:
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
    def parse_operation(op: dict[str, JSONValue], self_iri: str) -> Operation:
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
        document: dict[str, JSONValue],
    ) -> tuple[
        dict[str, JSONValue],
        list[Link],
        dict[str, Resource | tuple[Resource, ...]],
    ]:
        properties: dict[str, JSONValue] = {}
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

    def parse(self, document: dict[str, JSONValue]) -> Resource:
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
