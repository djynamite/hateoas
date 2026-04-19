from hateoas.adapters.hydra import HydraAdapter
from hateoas.core.resource import ClassRef, Link, Operation, Resource


def test_render_minimal_resource():
    adapter = HydraAdapter(context_url="/ctx")
    r = Resource(
        iri="/posts/1",
        classes=(ClassRef(name="Post"),),
        properties={"title": "Hi"},
    )
    doc = adapter.render(r)
    assert doc["@context"] == "/ctx"
    assert doc["@id"] == "/posts/1"
    assert doc["@type"] == "Post"
    assert doc["title"] == "Hi"
    assert "operation" not in doc


def test_render_no_classes_omits_type():
    adapter = HydraAdapter()
    doc = adapter.render(Resource(iri="/x"))
    assert "@type" not in doc


def test_render_multiple_classes_as_list():
    adapter = HydraAdapter()
    r = Resource(iri="/u/1", classes=(ClassRef(name="User"), ClassRef(name="Me")))
    doc = adapter.render(r)
    assert doc["@type"] == ["User", "Me"]


def test_self_link_is_elided():
    adapter = HydraAdapter()
    r = Resource(iri="/x", links=(Link(rel=("self",), href="/x"),))
    doc = adapter.render(r)
    assert "self" not in doc


def test_non_self_link_is_id_reference():
    adapter = HydraAdapter()
    r = Resource(iri="/x", links=(Link(rel=("author",), href="/users/7"),))
    doc = adapter.render(r)
    assert doc["author"] == {"@id": "/users/7"}


def test_link_with_multiple_rels_emits_each():
    adapter = HydraAdapter()
    r = Resource(iri="/x", links=(Link(rel=("author", "creator"), href="/u/7"),))
    doc = adapter.render(r)
    assert doc["author"] == {"@id": "/u/7"}
    assert doc["creator"] == {"@id": "/u/7"}


def test_multi_valued_rel_emits_array():
    adapter = HydraAdapter()
    r = Resource(
        iri="/x",
        links=(
            Link(rel=("tag",), href="/tags/a"),
            Link(rel=("tag",), href="/tags/b"),
            Link(rel=("tag",), href="/tags/c"),
        ),
    )
    doc = adapter.render(r)
    assert doc["tag"] == [
        {"@id": "/tags/a"},
        {"@id": "/tags/b"},
        {"@id": "/tags/c"},
    ]


def test_operation_with_input_fields_emits_supported_property():
    adapter = HydraAdapter()
    from hateoas.core.resource import Field, Operation, Resource

    op = Operation(
        name="create",
        method="POST",
        href="/widgets/",
        input_fields=(
            Field(name="title", type="text", required=True, title="Title"),
            Field(name="priority", type="number", description="0-10"),
        ),
    )
    r = Resource(iri="/widgets/", operations=(op,))
    doc = adapter.render(r)

    operation = doc["operation"][0]
    expects = operation["hydra:expects"]
    assert expects["@type"] == "hydra:Class"

    props = expects["hydra:supportedProperty"]
    by_name = {p["hydra:property"]: p for p in props}

    assert by_name["title"]["hydra:required"] is True
    assert by_name["title"]["hydra:title"] == "Title"
    assert by_name["priority"]["hydra:description"] == "0-10"


def test_operation_with_expects_and_returns():
    adapter = HydraAdapter()
    op = Operation(
        name="publish",
        method="POST",
        href="/posts/1/publish",
        title="Publish",
        input_class=ClassRef(name="PublishRequest"),
        output_class=ClassRef(name="Post"),
    )
    r = Resource(iri="/posts/1", operations=(op,))
    doc = adapter.render(r)
    assert doc["operation"] == [
        {
            "@type": "hydra:Operation",
            "hydra:method": "POST",
            "hydra:title": "Publish",
            "target": "/posts/1/publish",
            "hydra:expects": "PublishRequest",
            "hydra:returns": "Post",
        }
    ]


def test_operation_on_self_omits_target():
    adapter = HydraAdapter()
    op = Operation(name="edit", method="PATCH", href="/posts/1")
    r = Resource(iri="/posts/1", operations=(op,))
    doc = adapter.render(r)
    assert "target" not in doc["operation"][0]


def test_operation_without_title_expects_or_returns():
    adapter = HydraAdapter()
    op = Operation(name="delete", method="DELETE", href="/posts/1")
    r = Resource(iri="/posts/1", operations=(op,))
    rendered = adapter.render(r)["operation"][0]
    assert rendered == {"@type": "hydra:Operation", "hydra:method": "DELETE"}


def test_embedded_single_resource():
    adapter = HydraAdapter()
    inner = Resource(iri="/u/1", classes=(ClassRef(name="User"),), properties={"name": "Ada"})
    r = Resource(iri="/p/1", embedded={"author": inner})
    doc = adapter.render(r)
    assert doc["author"]["@id"] == "/u/1"
    assert doc["author"]["@type"] == "User"
    assert doc["author"]["name"] == "Ada"


def test_embedded_collection():
    adapter = HydraAdapter()
    items = (Resource(iri="/c/1"), Resource(iri="/c/2"))
    r = Resource(iri="/p/1", embedded={"comments": items})
    doc = adapter.render(r)
    assert [c["@id"] for c in doc["comments"]] == ["/c/1", "/c/2"]


def test_parse_extracts_id_type_and_properties():
    adapter = HydraAdapter()
    parsed = adapter.parse({"@context": "/ctx", "@id": "/p/1", "@type": "Post", "title": "Hi"})
    assert parsed.iri == "/p/1"
    assert parsed.classes == (ClassRef(name="Post"),)
    assert parsed.properties == {"title": "Hi"}


def test_parse_missing_type_gives_empty_classes():
    adapter = HydraAdapter()
    parsed = adapter.parse({"@id": "/x"})
    assert parsed.classes == ()


def test_parse_list_type_yields_multiple_classes():
    adapter = HydraAdapter()
    parsed = adapter.parse({"@id": "/x", "@type": ["A", "B"]})
    assert parsed.classes == (ClassRef(name="A"), ClassRef(name="B"))


def test_parse_distinguishes_link_and_embedded_and_collection():
    adapter = HydraAdapter()
    doc = {
        "@id": "/p/1",
        "@type": "Post",
        "next": {"@id": "/p/2"},
        "author": {"@id": "/u/7", "@type": "User", "name": "Ada"},
        "comments": [
            {"@id": "/c/1", "@type": "Comment", "body": "a"},
            {"@id": "/c/2", "@type": "Comment", "body": "b"},
        ],
    }
    parsed = adapter.parse(doc)
    assert parsed.links[0].href == "/p/2"
    assert parsed.embedded["author"].iri == "/u/7"
    comments = parsed.embedded["comments"]
    assert isinstance(comments, tuple)
    assert [c.iri for c in comments] == ["/c/1", "/c/2"]


def test_parse_empty_list_treated_as_property():
    adapter = HydraAdapter()
    parsed = adapter.parse({"@id": "/x", "tags": []})
    assert parsed.properties == {"tags": []}


def test_parse_operations_roundtrip():
    adapter = HydraAdapter()
    original = Resource(
        iri="/p/1",
        operations=(
            Operation(
                name="publish",
                method="POST",
                href="/p/1/publish",
                title="Publish",
                input_class=ClassRef(name="PublishRequest"),
                output_class=ClassRef(name="Post"),
            ),
            Operation(name="delete", method="DELETE", href="/p/1"),
        ),
    )
    parsed = adapter.parse(adapter.render(original))
    assert parsed.operations[0].method == "POST"
    assert parsed.operations[0].href == "/p/1/publish"
    assert parsed.operations[0].input_class == ClassRef(name="PublishRequest")
    assert parsed.operations[0].output_class == ClassRef(name="Post")
    assert parsed.operations[1].method == "DELETE"
    assert parsed.operations[1].href == "/p/1"


def test_content_type_is_json_ld():
    assert HydraAdapter().get_content_type() == "application/ld+json"
    assert HydraAdapter.get_content_type() == "application/ld+json"
