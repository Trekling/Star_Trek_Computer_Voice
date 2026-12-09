import importlib.util
from pathlib import Path
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch


PLUGIN = Path(__file__).resolve().parents[1] / 'hermes-plugin' / 'star-trek-voice' / '__init__.py'


class HermesVoiceTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PLUGIN.is_file(), 'The Hermes voice plugin does not exist yet')
        spec = importlib.util.spec_from_file_location('star_trek_voice', PLUGIN)
        assert spec is not None and spec.loader is not None
        self.voice = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.voice)
        self.hooks = {}
        self.calls = []
        self.played = []
        self.done = Event()
        self.ctx = SimpleNamespace(register_hook=self.hooks.__setitem__,
                                   on_unload=lambda callback: setattr(self, 'unload', callback),
                                   llm=SimpleNamespace(complete=self.complete))
        for name, substitute in [('redact', lambda text: text.replace('test-secret', '[redacted]')),
                                 ('server_ready', lambda: self.ready), ('play', self.play)]:
            mock = patch.object(self.voice, name, substitute)
            mock.start()
            self.addCleanup(mock.stop)
        self.ready = True
        self.voice.register(self.ctx)

    def complete(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(text='Diagnostics complete.')

    def play(self, text, stopped):
        self.played.append(text)
        self.done.set()

    def turn(self, *, platform='desktop', user_message='Status?', completed=True, failed=False):
        fields = dict(platform=platform, session_id='test', turn_id='turn')
        self.hooks['post_llm_call'](assistant_response='Diagnose abgeschlossen. test-secret',
                                    user_message=user_message, **fields)
        self.hooks['on_session_end'](completed=completed, failed=failed, interrupted=False, **fields)

    def test_desktop_turn_plays_a_short_redacted_english_adaptation(self):
        self.turn()
        self.assertTrue(self.done.wait(2))
        self.assertEqual(self.played, ['Diagnostics complete.'])
        messages = self.calls[0]['messages']
        self.assertIn('one to three', messages[0]['content'])
        self.assertNotIn('test-secret', messages[1]['content'])

    def test_last_line_requests_detailed_adaptation_for_this_turn(self):
        self.turn(user_message='Status?\nAusführlich vorlesen.')
        self.assertTrue(self.done.wait(2))
        self.assertIn('substantive', self.calls[0]['messages'][0]['content'])

    def test_failed_or_non_desktop_turn_does_not_speak(self):
        self.turn(failed=True)
        self.turn(platform='telegram')
        self.assertFalse(self.done.wait(0.15))
        self.assertEqual(self.calls, [])

    def test_attachment_path_is_not_sent(self):
        fields = dict(platform='desktop', session_id='test', turn_id='media')
        self.hooks['post_llm_call'](assistant_response='Datei bereit.\nHier ist MEDIA:"C:/private/my report.pdf"\nDiagnose abgeschlossen.', **fields)
        self.hooks['on_session_end'](completed=True, **fields)
        self.assertTrue(self.done.wait(2))
        sent = self.calls[0]['messages'][1]['content']
        self.assertIn('Diagnose abgeschlossen.', sent)
        self.assertNotIn('C:/private/', sent)

    def test_unload_discards_queued_narration(self):
        started = Event()
        unblock = Event()
        finished = Event()

        def complete(**kwargs):
            started.set()
            try:
                unblock.wait(2)
                return self.complete(**kwargs)
            finally:
                finished.set()

        self.ctx.llm.complete = complete
        self.turn()
        try:
            self.assertTrue(started.wait(2))
            self.turn()
            unload = getattr(self, 'unload', None)
            assert callable(unload), 'Plugin must register an unload callback'
            unload()
        finally:
            unblock.set()
        self.assertTrue(finished.wait(2))
        self.assertFalse(self.done.wait(0.15))
        self.assertEqual(len(self.calls), 1)

    def test_offline_server_does_not_trigger_a_model_call(self):
        self.ready = False
        self.turn()
        self.assertFalse(self.done.wait(0.15))
        self.assertEqual(self.calls, [])
