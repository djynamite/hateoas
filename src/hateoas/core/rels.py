from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


class RelRegistry:
    def __init__(self) -> None:
        self.rels: dict[str, str] = {}

    def register(self, name: str, iri: str) -> None:
        existing = self.rels.get(name)

        if existing is not None and existing != iri:
            raise ValueError(
                f"rel {name!r} already registered to {existing!r}, cannot rebind to {iri!r}"
            )

        self.rels[name] = iri

    def resolve(self, name: str) -> str:
        try:
            return self.rels[name]
        except KeyError:
            raise KeyError(f"unknown rel: {name!r}") from None

    def __contains__(self, name: object) -> bool:
        return name in self.rels

    def __iter__(self) -> Iterator[tuple[str, str]]:
        return iter(self.rels.items())

    def __len__(self) -> int:
        return len(self.rels)
