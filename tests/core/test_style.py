from hateoas.core.style import StyleDeclaration, StyleDefinition, annotate, iri


def test_annotate_captures_generic_fields():
    decl = annotate(type="color", title="Primary", description="The main color")
    assert isinstance(decl, StyleDeclaration)
    assert decl.type == "color"
    assert decl.title == "Primary"
    assert decl.description == "The main color"


def test_annotate_defaults_everything_to_none():
    decl = annotate()
    assert decl.type is None
    assert decl.title is None
    assert decl.required is None
    assert decl.readable is None
    assert decl.writable is None
    assert decl.value is None
    assert decl.range is None
    assert dict(decl.extensions) == {}


def test_annotate_collects_extension_kwargs():
    decl = annotate(type="number", hydra_range="xsd:integer", hal_regex=r"^\d+$")
    assert decl.type == "number"
    assert decl.extensions["hydra_range"] == "xsd:integer"
    assert decl.extensions["hal_regex"] == r"^\d+$"


def test_style_definition_requires_type():
    definition = StyleDefinition(type="text")
    assert definition.type == "text"
    assert definition.required is False
    assert definition.readable is True
    assert definition.writable is True


def test_iri_returns_key_value_tuple():
    entry = iri("hydra:range", "xsd:integer")
    assert entry == ("hydra:range", "xsd:integer")


def test_annotate_accepts_iri_positional_entries():
    decl = annotate(
        iri("hydra:range", "xsd:integer"),
        iri("schema:domainIncludes", "schema:Product"),
        title="Name",
    )
    assert decl.title == "Name"
    assert decl.extensions["hydra:range"] == "xsd:integer"
    assert decl.extensions["schema:domainIncludes"] == "schema:Product"


def test_annotate_mixes_iri_entries_and_kwargs():
    decl = annotate(iri("hydra:range", "xsd:string"), custom_kwarg="value")
    assert decl.extensions["hydra:range"] == "xsd:string"
    assert decl.extensions["custom_kwarg"] == "value"
