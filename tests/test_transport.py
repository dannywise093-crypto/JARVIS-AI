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


def test_authentication_rejects_malformed_signed_messages():
    auth = MessageAuthenticator()
    key = b"k" * 32
    malformed = [
        {},
        {"issued_at": "not-a-date", "nonce": "n", "message_id": "m", "device_id": "d"},
        {"issued_at": "2026-12-16T12:00:00", "nonce": "n", "message_id": "m", "device_id": "d"},
        {"issued_at": "2026-12-16T12:00:00+00:00", "nonce": "", "message_id": "m", "device_id": "d"},
        {"issued_at": "2026-12-16T12:00:00+00:00", "nonce": "n", "message_id": "m", "device_id": ""},
    ]
    for message in malformed:
        assert not auth.verify(message, auth.sign(message, key), key, now=1797422400)


def test_authentication_enforces_replay_cache_capacity():
    auth = MessageAuthenticator(max_entries=1)
    key = b"k" * 32
    first = MessageEnvelope.create("device-host-01", "device.status", {}).to_dict()
    second = MessageEnvelope.create("device-host-02", "device.status", {}).to_dict()
    assert auth.verify(first, auth.sign(first, key), key)
    assert not auth.verify(second, auth.sign(second, key), key)


def test_signing_rejects_short_keys_and_non_object_messages():
    auth = MessageAuthenticator()
    with pytest.raises(ValueError):
        auth.sign({}, b"short")
    with pytest.raises(TypeError):
        auth.sign([], b"k" * 32)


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
