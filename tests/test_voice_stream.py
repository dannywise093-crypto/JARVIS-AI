import pytest

from jarvis.voice.stream import AudioFrameChannel

FMT = "audio/pcm;rate=16000;channels=1"


def test_channel_preserves_order_and_sequence():
    channel = AudioFrameChannel(max_frames=3, max_frame_bytes=8, max_total_bytes=16)
    first = channel.publish(b"\x01\x00", FMT)
    second = channel.publish(b"\x02\x00", FMT)
    assert (first.sequence, second.sequence) == (1, 2)
    assert channel.read() == first
    assert channel.read() == second
    assert channel.read() is None


def test_channel_applies_frame_count_backpressure():
    channel = AudioFrameChannel(max_frames=1, max_frame_bytes=8, max_total_bytes=8)
    channel.publish(b"\x01\x00", FMT)
    with pytest.raises(BufferError):
        channel.publish(b"\x02\x00", FMT)
    assert channel.snapshot()["queued_frames"] == 1


def test_channel_applies_total_byte_limit():
    channel = AudioFrameChannel(max_frames=4, max_frame_bytes=4, max_total_bytes=4)
    channel.publish(b"\x01\x00", FMT)
    channel.publish(b"\x02\x00", FMT)
    with pytest.raises(BufferError):
        channel.publish(b"\x03\x00", FMT)


@pytest.mark.parametrize("payload, content_type", [
    (b"", FMT), (b"x", FMT), (b"\x00\x00", "audio/wav"),
])
def test_channel_rejects_invalid_frames(payload, content_type):
    channel = AudioFrameChannel()
    with pytest.raises(ValueError):
        channel.publish(payload, content_type)


def test_channel_close_discards_buffer_and_rejects_new_frames():
    channel = AudioFrameChannel()
    channel.publish(b"\x01\x00", FMT)
    channel.close()
    assert channel.closed
    assert channel.read() is None
    assert channel.snapshot()["queued_bytes"] == 0
    with pytest.raises(RuntimeError):
        channel.publish(b"\x02\x00", FMT)


def test_channel_validates_limits():
    with pytest.raises(ValueError):
        AudioFrameChannel(max_frames=0)
    with pytest.raises(ValueError):
        AudioFrameChannel(max_frame_bytes=8, max_total_bytes=4)
