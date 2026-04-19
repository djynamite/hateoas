""" Field-level style declarations and definitions for hypermedia adapters.

A :class:`StyleDeclaration` captures user intent in format-agnostic terms
(title, type hint, required, etc.). An adapter translates a declaration into
a :class:`StyleDefinition` — the same shape with every field resolved —
which the adapter's rendering logic consumes.

Adapters interpret the generic field names (``title``, ``description``, ...)
according to their own format vocabulary.

"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple

from hateoas.core.types import JSONValue

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True, slots=True)
class StyleDeclaration:
    """ User's intent for a field, with unset values deferred to the adapter.

    Every attribute is optional; ``None`` signals "adapter decides."

    """

    type: str | None = None
    title: str | None = None
    description: str | None = None
    required: bool | None = None
    readable: bool | None = None
    writable: bool | None = None
    value: JSONValue = None
    range: str | None = None
    extensions: Mapping[str, JSONValue] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class StyleDefinition:
    """ Resolved, render-ready style for a field.

    Produced by :meth:`HypermediaAdapter.translate_style`, consumed by the
    adapter's rendering logic.

    """

    type: str
    title: str | None = None
    description: str | None = None
    required: bool = False
    readable: bool = True
    writable: bool = True
    value: JSONValue = None
    range: str | None = None
    extensions: Mapping[str, JSONValue] = field(default_factory=dict)


class iri(NamedTuple):
    """ IRI-keyed annotation entry for placement in :func:`annotate`.

    Use this for extension keys that contain characters — like ``:`` —
    not valid in Python keyword argument names. A sequence of these
    converts cleanly to a dict via ``dict(entries)``.

    """

    key: str
    value: JSONValue


def annotate(
    *iri_entries: iri,
    type: str | None = None,
    title: str | None = None,
    description: str | None = None,
    required: bool | None = None,
    readable: bool | None = None,
    writable: bool | None = None,
    value: JSONValue = None,
    range: str | None = None,
    **extensions: JSONValue,
) -> StyleDeclaration:
    """ Build a :class:`StyleDeclaration` for placement in a field's style dict.

    :param iri_entries: Positional ``(key, value)`` pairs produced by
        :func:`iri`, used for extension keys not expressible as keyword args.
    :param str type: Generic type hint (e.g., ``"text"``, ``"number"``, ``"color"``).
    :param str title: Human-readable label.
    :param str description: Help text for the field.
    :param bool required: Whether the field is required.
    :param bool readable: Whether the field appears in responses.
    :param bool writable: Whether the field is accepted on input.
    :param value: Default or pre-filled value.
    :param str range: Type IRI or class reference (for formats like Hydra).
    :param extensions: Keyword-form extension entries (identifier-friendly keys).
    :returns: A declaration suitable for :meth:`HypermediaAdapter.translate_style`.
    :rtype: StyleDeclaration

    """

    merged_extensions: dict[str, JSONValue] = dict(extensions)
    merged_extensions.update(dict(iri_entries))

    return StyleDeclaration(
        type=type,
        title=title,
        description=description,
        required=required,
        readable=readable,
        writable=writable,
        value=value,
        range=range,
        extensions=merged_extensions,
    )
