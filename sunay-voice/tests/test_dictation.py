import threading
from types import SimpleNamespace
from unittest.mock import Mock

from sunay_voice.daemon import Daemon


def test_dictation_previews_without_passing_text_to_assistant():
    daemon = object.__new__(Daemon)
    daemon.assistant = Mock()
    daemon.busy = threading.Lock()
    daemon.card = Mock()
    daemon.recorder = SimpleNamespace(record=lambda *args, **kwargs: True)
    daemon.stt = Mock()
    daemon.stt.transcribe.return_value = "Turn off Wi-Fi."
    daemon.recording = False

    daemon._listen_and_act(dictation=True)

    assert daemon.stt.transcribe.call_args.kwargs == {"local_only": True}
    daemon.card.show_dictation.assert_called_once_with("Turn off Wi-Fi.")
    daemon.assistant.handle_text.assert_not_called()
    assert [call.args for call in daemon.assistant.history.log.call_args_list] == [
        ("microphone_started",), ("microphone_stopped",),
    ]
    assert not daemon.busy.locked()
