from hateoas.adapters.base import HypermediaAdapter
from hateoas.adapters.hydra import HydraAdapter
from hateoas.core.style import StyleDefinition, annotate


def test_translate_style_resolves_defaults_for_unset_declaration():
    definition = HydraAdapter().translate_style(annotate())
    assert isinstance(definition, StyleDefinition)
    assert definition.type == "text"
    assert definition.required is False
    assert definition.readable is True
    assert definition.writable is True


def test_translate_style_carries_set_fields_through():
    decl = annotate(type="color", title="Primary", description="Main color", required=True)
    definition = HydraAdapter().translate_style(decl)
    assert definition.type == "color"
    assert definition.title == "Primary"
    assert definition.description == "Main color"
    assert definition.required is True


def test_translate_style_preserves_extensions():
    decl = annotate(type="number", hydra_range="xsd:integer")
    definition = HydraAdapter().translate_style(decl)
    assert definition.extensions["hydra_range"] == "xsd:integer"


def test_base_adapter_render_context_returns_none():
    """Adapters without a context document return None by default."""

    class BareAdapter(HypermediaAdapter):
        CONTENT_TYPE = "application/x-bare"

    assert BareAdapter().render_context() is None


def test_hydra_adapter_render_context_returns_jsonld_context():
    document = HydraAdapter().render_context()
    assert document is not None
    assert "@context" in document

    context = document["@context"]
    assert isinstance(context, dict)
    assert "hydra" in context
    assert context["hydra"].startswith("http")
