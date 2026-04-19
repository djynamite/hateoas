from dataclasses import FrozenInstanceError

import pytest

from hateoas.core.resource import ClassRef, Field, Link, Operation, Resource


def test_resource_is_frozen():
    r = Resource(iri="/x")
    with pytest.raises(FrozenInstanceError):
        r.iri = "/y"  # type: ignore[misc]


def test_resource_defaults_are_empty():
    r = Resource(iri="/x")
    assert r.classes == ()
    assert dict(r.properties) == {}
    assert r.links == ()
    assert r.operations == ()
    assert dict(r.embedded) == {}


def test_resource_default_mappings_are_shared_and_immutable():
    a = Resource(iri="/a")
    b = Resource(iri="/b")
    assert a.properties is b.properties
    with pytest.raises(TypeError):
        a.properties["leak"] = 1  # type: ignore[index]


def test_classref_carries_optional_iri():
    c = ClassRef(name="Post", iri="http://schema.org/Article")
    assert c.name == "Post"
    assert c.iri == "http://schema.org/Article"


def test_link_preserves_multi_rel_tuple():
    link = Link(rel=("author", "creator"), href="/u/7")
    assert link.rel == ("author", "creator")


def test_field_defaults():
    f = Field(name="title")
    assert f.type == "text"
    assert f.required is False
    assert f.readable is True
    assert f.writable is True
    assert f.value is None
    assert f.range is None


def test_operation_carries_input_output_classes():
    op = Operation(
        name="publish",
        method="POST",
        href="/posts/1/publish",
        input_class=ClassRef(name="PublishRequest"),
        output_class=ClassRef(name="Post"),
    )
    assert op.input_class == ClassRef(name="PublishRequest")
    assert op.output_class == ClassRef(name="Post")
    assert op.content_type == "application/json"


def test_resource_accepts_tuple_and_single_embedded():
    child = Resource(iri="/c/1")
    parent = Resource(iri="/p/1", embedded={"author": child, "comments": (child,)})
    assert parent.embedded["author"] is child
    comments = parent.embedded["comments"]
    assert isinstance(comments, tuple)
    assert comments[0] is child
