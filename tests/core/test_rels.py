import pytest

from hateoas.core.rels import RelRegistry


def test_register_and_resolve():
    r = RelRegistry()
    r.register("author", "http://example.com/rels/author")
    assert r.resolve("author") == "http://example.com/rels/author"


def test_idempotent_registration_is_allowed():
    r = RelRegistry()
    r.register("author", "http://x")
    r.register("author", "http://x")
    assert r.resolve("author") == "http://x"


def test_conflicting_registration_raises():
    r = RelRegistry()
    r.register("author", "http://x")
    with pytest.raises(ValueError, match="already registered"):
        r.register("author", "http://y")


def test_unknown_rel_raises():
    r = RelRegistry()
    with pytest.raises(KeyError):
        r.resolve("nope")


def test_contains_iter_and_len():
    r = RelRegistry()
    r.register("a", "http://a")
    r.register("b", "http://b")
    assert "a" in r
    assert "missing" not in r
    assert len(r) == 2
    assert dict(r) == {"a": "http://a", "b": "http://b"}
