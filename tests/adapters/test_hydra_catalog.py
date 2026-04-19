from hateoas.adapters.hydra import HydraAdapter
from hateoas.core.catalog import Catalog, ClassDescriptor
from hateoas.core.resource import ClassRef, Field, Operation


def test_render_empty_catalog_produces_api_documentation():
    adapter = HydraAdapter()
    doc = adapter.render_catalog(Catalog(iri="/api/doc"))

    assert doc["@type"] == "hydra:ApiDocumentation"
    assert doc["@id"] == "/api/doc"
    assert doc["hydra:supportedClass"] == []


def test_render_catalog_emits_supported_class_entries():
    adapter = HydraAdapter()
    catalog = Catalog(
        iri="/api/doc",
        classes=(
            ClassDescriptor(
                classes=(ClassRef(name="blog.Post"),),
                supported_properties=(
                    Field(name="title", title="Title", required=True),
                    Field(name="body", title="Body"),
                ),
                supported_operations=(
                    Operation(
                        name="retrieve",
                        method="GET",
                        href="/posts/{id}/",
                    ),
                ),
            ),
        ),
    )

    doc = adapter.render_catalog(catalog)
    supported = doc["hydra:supportedClass"]
    assert len(supported) == 1

    entry = supported[0]
    assert entry["@type"] == "hydra:Class"
    assert entry["@id"] == "blog.Post"

    prop_names = {p["hydra:property"] for p in entry["hydra:supportedProperty"]}
    assert prop_names == {"title", "body"}

    ops = entry["hydra:supportedOperation"]
    assert ops[0]["hydra:method"] == "GET"


def test_render_catalog_with_multiple_classes():
    adapter = HydraAdapter()
    catalog = Catalog(
        iri="/api/doc",
        classes=(
            ClassDescriptor(classes=(ClassRef(name="blog.Post"),)),
            ClassDescriptor(classes=(ClassRef(name="blog.Author"),)),
        ),
    )

    doc = adapter.render_catalog(catalog)
    ids = {e["@id"] for e in doc["hydra:supportedClass"]}
    assert ids == {"blog.Post", "blog.Author"}


def test_class_with_multiple_class_refs_uses_first_as_id_and_others_as_type():
    adapter = HydraAdapter()
    catalog = Catalog(
        iri="/api/doc",
        classes=(
            ClassDescriptor(
                classes=(
                    ClassRef(name="blog.Post"),
                    ClassRef(name="schema:BlogPosting"),
                ),
            ),
        ),
    )

    doc = adapter.render_catalog(catalog)
    entry = doc["hydra:supportedClass"][0]
    assert entry["@id"] == "blog.Post"
    assert entry["@type"] == ["hydra:Class", "schema:BlogPosting"]
