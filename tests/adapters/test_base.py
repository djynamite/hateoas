import beckon
import pytest
from zope.interface.verify import verifyClass, verifyObject

from hateoas.adapters.base import HypermediaAdapter, IHypermediaAdapter
from hateoas.adapters.errors import NoContentTypeError
from hateoas.adapters.hydra import HydraAdapter


def test_hydra_adapter_class_verifies_against_interface():
    assert verifyClass(IHypermediaAdapter.interface, HydraAdapter)


def test_hydra_adapter_instance_verifies_against_interface():
    assert verifyObject(IHypermediaAdapter.interface, HydraAdapter())


def test_hydra_adapter_is_registered_by_content_type():
    resolved = beckon(IHypermediaAdapter, HydraAdapter.get_content_type())
    assert resolved is HydraAdapter


def test_adapter_registry_lists_hydra():
    registered = dict(beckon(IHypermediaAdapter))
    assert registered[HydraAdapter.get_content_type()] is HydraAdapter


def test_missing_content_type_raises_with_explanatory_message():
    class Anonymous(HypermediaAdapter):
        pass

    with pytest.raises(NoContentTypeError) as exc_info:
        Anonymous.get_content_type()

    message = str(exc_info.value)
    assert "Anonymous" in message
    assert "CONTENT_TYPE" in message
    assert "get_content_type" in message


def test_empty_content_type_raises():
    class Empty(HypermediaAdapter):
        CONTENT_TYPE = ""

    with pytest.raises(NoContentTypeError):
        Empty.get_content_type()
