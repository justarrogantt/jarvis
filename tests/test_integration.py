import json
from datetime import datetime
from unittest import TestCase
from unittest.mock import call, patch

import os_ops
import path_add

from tests.support import TemporaryCatalog, load_voice_assistant


class CatalogIntegrationTests(TemporaryCatalog, TestCase):
    def setUp(self):
        self.directory = self.use_temporary_catalog()
        self.start_program = self.enterContext(patch.object(os_ops.os, 'startfile', create=True))

    def test_first_use_creates_catalog_and_respects_decline(self):
        with patch('builtins.input', side_effect=['editor', 'n']):
            os_ops.file_opening()
        self.assertEqual(json.loads(self.catalog.read_text(encoding='utf8')), {})
        self.start_program.assert_not_called()

    def test_existing_record_is_read_and_used_for_launch(self):
        self.catalog.write_text('{"Editor.exe": "saved/Editor.exe"}', encoding='utf8')
        with patch('builtins.input', return_value='editor') as ask:
            os_ops.file_opening()
        self.start_program.assert_called_once_with('saved/Editor.exe')
        ask.assert_called_once()

    def test_accepted_addition_finds_program_and_persists_path_for_next_use(self):
        programs = self.directory / 'Programs' / 'Utilities'
        programs.mkdir(parents=True)
        executable = programs / 'Editor.exe'
        executable.touch()
        actual_search = path_add.find_file_pathlib

        def search_fixture(name, _system_root):
            return actual_search(name, self.directory / 'Programs')

        with (
            patch('builtins.input', side_effect=['editor', 'y']),
            patch('builtins.print'),
            patch.object(os_ops, 'sleep'),
            patch.object(path_add, 'find_file_pathlib', side_effect=search_fixture) as search,
        ):
            os_ops.file_opening()
        search.assert_called_once_with('Editor.exe', 'C:/')
        self.assertEqual(json.loads(self.catalog.read_text(encoding='utf8')), {
            'Editor.exe': str(executable),
        })
        self.start_program.assert_called_once_with(str(executable))

        self.start_program.reset_mock()
        with patch('builtins.input', return_value='editor') as ask:
            os_ops.file_opening()
        ask.assert_called_once()
        self.start_program.assert_called_once_with(str(executable))

    def test_rebuilt_catalog_is_usable_after_invalid_json(self):
        self.catalog.write_text('{broken', encoding='utf8')
        executable = self.directory / 'Editor.exe'
        executable.touch()
        path_add.file_add(executable.name, self.directory)
        with patch('builtins.input', return_value='editor'):
            os_ops.file_opening()
        self.assertEqual(json.loads(self.catalog.read_text(encoding='utf8')), {
            'Editor.exe': str(executable),
        })
        self.start_program.assert_called_once_with(str(executable))


class VoiceIntegrationTests(TestCase):
    def test_greeting_passes_both_messages_to_speech_engine_in_order(self):
        assistant, engine = load_voice_assistant()
        with patch.object(assistant, 'datetime') as clock:
            clock.now.return_value = datetime(2026, 1, 1, 6)
            assistant.greetings()
        self.assertEqual(engine.mock_calls, [
            call.say('Доброе утро, сэр'),
            call.runAndWait(),
            call.say('Я голосовой ассистент Мира, чем могу вам помочь?'),
            call.runAndWait(),
        ])
