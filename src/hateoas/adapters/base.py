from __future__ import annotations

from beckon import BeckonInterface
from zope.interface import Interface

from hateoas.adapters.errors import NoContentTypeError

CONTENT_TYPE_ATTRIBUTE = "CONTENT_TYPE"


class _IHypermediaAdapter(Interface):
    def get_content_type():
        """Get the MIME content type this adapter emits and accepts."""

    def render(resource):
        """Render a Resource into a format-specific document dict."""

    def parse(document):
        """Parse a format-specific document dict into a Resource."""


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


IHypermediaAdapter = BeckonInterface(_IHypermediaAdapter)
