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


def test_operation_classes_appended_to_type_array():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="create",
        method="POST",
        href="/widgets/",
        classes=(ClassRef(name="CreateAction"),),
    )
    r = Resource(iri="/widgets/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert rendered_op["@type"] == ["hydra:Operation", "hydra:CreateAction"]


def test_bare_hydra_vocabulary_name_is_auto_qualified():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="delete",
        method="DELETE",
        href="/widgets/1/",
        classes=(ClassRef(name="DeleteAction"),),
    )
    r = Resource(iri="/widgets/1/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert "hydra:DeleteAction" in rendered_op["@type"]


def test_already_qualified_name_passes_through():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="publish",
        method="POST",
        href="/posts/",
        classes=(ClassRef(name="schema:PublishAction"),),
    )
    r = Resource(iri="/posts/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert "schema:PublishAction" in rendered_op["@type"]


def test_dotted_class_name_passes_through():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="publish",
        method="POST",
        href="/posts/",
        classes=(ClassRef(name="blog.PublishAction"),),
    )
    r = Resource(iri="/posts/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert "blog.PublishAction" in rendered_op["@type"]


def test_resource_collection_type_is_auto_qualified():
    from hateoas.core.resource import ClassRef, Resource

    adapter = HydraAdapter()
    r = Resource(iri="/widgets/", classes=(ClassRef(name="Collection"),))
    doc = adapter.render(r)

    assert doc["@type"] == "hydra:Collection"


def test_operation_with_multiple_classes_emits_full_array():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="delete",
        method="DELETE",
        href="/widgets/1/",
        classes=(ClassRef(name="DeleteAction"), ClassRef(name="blog.ArchivePost")),
    )
    r = Resource(iri="/widgets/1/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert rendered_op["@type"] == [
        "hydra:Operation",
        "hydra:DeleteAction",
        "blog.ArchivePost",
    ]


def test_operation_without_classes_emits_bare_type_string():
    from hateoas.core.resource import Operation, Resource

    adapter = HydraAdapter()
    op = Operation(name="list", method="GET", href="/widgets/")
    r = Resource(iri="/widgets/", operations=(op,))
    doc = adapter.render(r)

    rendered_op = doc["operation"][0]
    assert rendered_op["@type"] == "hydra:Operation"


def test_supported_property_passes_through_field_extensions():
    from hateoas.core.resource import Field, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="create",
        method="POST",
        href="/widgets/",
        input_fields=(
            Field(
                name="priority",
                type="number",
                extensions={"hydra:range": "xsd:integer", "schema:label": "Priority"},
            ),
        ),
    )
    r = Resource(iri="/widgets/", operations=(op,))
    doc = adapter.render(r)

    operation = doc["operation"][0]
    props = operation["hydra:expects"]["hydra:supportedProperty"]
    entry = props[0]

    assert entry["hydra:range"] == "xsd:integer"
    assert entry["schema:label"] == "Priority"


def test_supported_property_extensions_override_defaults():
    """User-supplied extensions win over our standard key emission."""

    from hateoas.core.resource import Field, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="create",
        method="POST",
        href="/widgets/",
        input_fields=(
            Field(name="x", required=True, extensions={"hydra:required": False}),
        ),
    )
    r = Resource(iri="/widgets/", operations=(op,))
    doc = adapter.render(r)

    entry = doc["operation"][0]["hydra:expects"]["hydra:supportedProperty"][0]
    assert entry["hydra:required"] is False


def test_operation_with_output_fields_emits_returns_class_with_supported_property():
    from hateoas.core.resource import Field, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="retrieve",
        method="GET",
        href="/widgets/1/",
        output_fields=(
            Field(name="name", type="text", title="Widget Name"),
            Field(name="greeting", type="text", description="Computed greeting"),
        ),
    )
    r = Resource(iri="/widgets/1/", operations=(op,))
    doc = adapter.render(r)

    rendered = doc["operation"][0]
    returns = rendered["hydra:returns"]
    assert returns["@type"] == "hydra:Class"

    props = {p["hydra:property"]: p for p in returns["hydra:supportedProperty"]}
    assert props["name"]["hydra:title"] == "Widget Name"
    assert props["greeting"]["hydra:description"] == "Computed greeting"


def test_operation_without_output_fields_emits_bare_returns_class():
    from hateoas.core.resource import ClassRef, Operation, Resource

    adapter = HydraAdapter()
    op = Operation(
        name="retrieve",
        method="GET",
        href="/widgets/1/",
        output_class=ClassRef(name="Widget"),
    )
    r = Resource(iri="/widgets/1/", operations=(op,))
    doc = adapter.render(r)

    assert doc["operation"][0]["hydra:returns"] == "Widget"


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
