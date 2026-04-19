from hateoas.core.catalog import Catalog, ClassDescriptor
from hateoas.core.resource import ClassRef, Field, Operation


def test_class_descriptor_carries_identity_properties_and_operations():
    desc = ClassDescriptor(
        classes=(ClassRef(name="blog.Post"),),
        supported_properties=(Field(name="title", required=True),),
        supported_operations=(
            Operation(name="retrieve", method="GET", href="/posts/{id}/"),
        ),
    )
    assert desc.classes[0].name == "blog.Post"
    assert desc.supported_properties[0].name == "title"
    assert desc.supported_operations[0].method == "GET"


def test_class_descriptor_defaults_to_empty_tuples():
    desc = ClassDescriptor(classes=(ClassRef(name="blog.Post"),))
    assert desc.supported_properties == ()
    assert desc.supported_operations == ()


def test_catalog_carries_iri_and_class_descriptors():
    catalog = Catalog(
        iri="/api/doc",
        classes=(
            ClassDescriptor(classes=(ClassRef(name="blog.Post"),)),
            ClassDescriptor(classes=(ClassRef(name="blog.Author"),)),
        ),
    )
    assert catalog.iri == "/api/doc"
    assert len(catalog.classes) == 2
    names = {d.classes[0].name for d in catalog.classes}
    assert names == {"blog.Post", "blog.Author"}


def test_catalog_defaults_to_no_classes():
    catalog = Catalog(iri="/api/doc")
    assert catalog.classes == ()
