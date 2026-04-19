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
from typing import TYPE_CHECKING, Any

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
    value: Any = None
    range: str | None = None
    extensions: Mapping[str, Any] = field(default_factory=dict)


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
    value: Any = None
    range: str | None = None
    extensions: Mapping[str, Any] = field(default_factory=dict)


def annotate(
    *,
    type: str | None = None,
    title: str | None = None,
    description: str | None = None,
    required: bool | None = None,
    readable: bool | None = None,
    writable: bool | None = None,
    value: Any = None,
    range: str | None = None,
    **extensions: Any,
) -> StyleDeclaration:
    """ Build a :class:`StyleDeclaration` for placement in a field's style dict.

    :param str type: Generic type hint (e.g., ``"text"``, ``"number"``, ``"color"``).
    :param str title: Human-readable label.
    :param str description: Help text for the field.
    :param bool required: Whether the field is required.
    :param bool readable: Whether the field appears in responses.
    :param bool writable: Whether the field is accepted on input.
    :param value: Default or pre-filled value.
    :param str range: Type IRI or class reference (for formats like Hydra).
    :param extensions: Adapter-specific keyword arguments captured verbatim.
    :returns: A declaration suitable for :meth:`HypermediaAdapter.translate_style`.
    :rtype: StyleDeclaration

    """

    return StyleDeclaration(
        type=type,
        title=title,
        description=description,
        required=required,
        readable=readable,
        writable=writable,
        value=value,
        range=range,
        extensions=dict(extensions),
    )
