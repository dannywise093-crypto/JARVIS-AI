import pytest
from jarvis.voice.realtime import BargeInController, VoiceActivityDetector

def pcm(value, samples=160):
    value = max(-32768, min(32767, value))
    return b"".join(value.to_bytes(2, "little", signed=True) for _ in range(samples))

def test_vad_detects_speech_after_required_consecutive_frames():
    detector = VoiceActivityDetector(threshold=400, start_frames=2)
    assert detector.process(pcm(0)).speaking is False
    assert detector.process(pcm(1500)).speech_started is False
    result = detector.process(pcm(1500))
    assert result.speech_started and result.speaking

def test_vad_uses_silence_hangover():
    detector = VoiceActivityDetector(threshold=400, start_frames=1, end_silence_frames=2)
    assert detector.process(pcm(1500)).speech_started
    assert detector.process(pcm(0)).speech_ended is False
    assert detector.process(pcm(0)).speech_ended is True

def test_vad_rejects_invalid_and_oversized_frames():
    detector = VoiceActivityDetector(max_frame_bytes=4)
    with pytest.raises(ValueError): detector.process(b"x")
    with pytest.raises(ValueError): detector.process(b"\x00")
    with pytest.raises(ValueError): detector.process(pcm(1, samples=4))

def test_barge_in_stops_active_playback_once():
    stopped = []
    controller = BargeInController(lambda: stopped.append(True))
    assert controller.user_speech_started() is False
    controller.playback_started()
    assert controller.user_speech_started() is True
    assert controller.interrupted is True
    assert controller.user_speech_started() is False
    assert stopped == [True]

def test_playback_completion_clears_active_state():
    controller = BargeInController(lambda: pytest.fail("unexpected interruption"))
    controller.playback_started()
    controller.playback_finished()
    assert controller.user_speech_started() is False
