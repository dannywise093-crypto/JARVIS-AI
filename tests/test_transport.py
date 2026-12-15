import time
import pytest

from jarvis.transport.envelope import MessageEnvelope
from jarvis.transport.security import MessageAuthenticator
from jarvis.transport.registry import TransportRegistry


def test_envelope_is_platform_neutral_and_namespaced():
    envelope = MessageEnvelope.create("device-host-01", "device.status", {"detail": "basic"})
    assert envelope.to_dict()["capability"] == "device.status"
    with pytest.raises(ValueError):
        MessageEnvelope.create("bad id", "device.status", {})


def test_hmac_authentication_and_replay_protection():
    auth = MessageAuthenticator(max_age_seconds=60)
    key = b"k" * 32
    message = MessageEnvelope.create("device-host-01", "device.status", {}).to_dict()
    signature = auth.sign(message, key)
    assert auth.verify(message, signature, key)
    assert not auth.verify(message, signature, key)


def test_authentication_rejects_tampering_and_wrong_key():
    auth = MessageAuthenticator()
    key = b"a" * 32
    message = MessageEnvelope.create("device-host-01", "device.status", {}).to_dict()
    signature = auth.sign(message, key)
    altered = dict(message, capability="device.reboot")
    assert not auth.verify(altered, signature, key)
    assert not auth.verify(message, signature, b"b" * 32)


def test_authentication_rejects_expired_messages():
    auth = MessageAuthenticator(max_age_seconds=5)
    key = b"k" * 32
    message = MessageEnvelope.create("device-host-01", "device.status", {}).to_dict()
    signature = auth.sign(message, key)
    assert not auth.verify(message, signature, key, now=time.time() + 10)


def test_transport_registry_only_lists_registered_providers():
    registry = TransportRegistry()
    class LocalTransport:
        transport_id = "test-local"
        def send(self, device_id, message):
            return {"accepted": True}
    assert registry.inventory() == []
    registry.register(LocalTransport())
    assert registry.get("test-local") is not None
    with pytest.raises(ValueError):
        registry.register(LocalTransport())
