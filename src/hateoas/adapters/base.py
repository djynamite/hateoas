from __future__ import annotations

from typing import TYPE_CHECKING

from beckon import BeckonInterface
from zope.interface import Interface

from hateoas.adapters.errors import NoContentTypeError
from hateoas.core.style import StyleDeclaration, StyleDefinition

if TYPE_CHECKING:
    pass


CONTENT_TYPE_ATTRIBUTE = "CONTENT_TYPE"
DEFAULT_TYPE = "text"


class _IHypermediaAdapter(Interface):
    def get_content_type():
        """Get the MIME content type this adapter emits and accepts."""

    def render(resource):
        """Render a Resource into a format-specific document dict."""

    def parse(document):
        """Parse a format-specific document dict into a Resource."""

    def translate_style(declaration):
        """Resolve a StyleDeclaration into a render-ready StyleDefinition."""


class HypermediaAdapter:
    @classmethod
    def get_content_type(cls) -> str:
        content_type: str | None = getattr(cls, CONTENT_TYPE_ATTRIBUTE, None)

        if not content_type:
            raise NoContentTypeError(
                NoContentTypeError.TEMPLATE.format(
                    class_name=cls.__name__,
                    expected_attribute=CONTENT_TYPE_ATTRIBUTE,
                    expected_callable=cls.get_content_type.__name__,
                )
            )

        return content_type

    def translate_style(self, declaration: StyleDeclaration) -> StyleDefinition:
        """Resolve a StyleDeclaration into a StyleDefinition using generic defaults.

        Adapters override this to apply format-specific inference (e.g., mapping
        a generic ``type="color"`` to an XSD datatype for Hydra).

        """

        if declaration.required is not None:
            required = declaration.required
        else:
            required = False

        if declaration.readable is not None:
            readable = declaration.readable
        else:
            readable = True

        if declaration.writable is not None:
            writable = declaration.writable
        else:
            writable = True

        return StyleDefinition(
            type=declaration.type or DEFAULT_TYPE,
            title=declaration.title,
            description=declaration.description,
            required=required,
            readable=readable,
            writable=writable,
            value=declaration.value,
            range=declaration.range,
            extensions=declaration.extensions,
        )


IHypermediaAdapter = BeckonInterface(_IHypermediaAdapter)
