import json
from unittest import TestCase
from unittest.mock import call, mock_open, patch

import os_ops
import path_add


class CatalogStorageTests(TestCase):
    def mock_catalog(self, *, exists=True, contents='{}'):
        file = mock_open(read_data=contents)
        probe = self.enterContext(patch.object(path_add.os.path, 'exists', return_value=exists))
        self.enterContext(patch.object(path_add, 'open', file, create=True))
        return probe, file

    def assert_written_catalog(self, file, expected):
        written = ''.join(args[0] for args, _ in file().write.call_args_list)
        self.assertEqual(json.loads(written), expected)

    def add_editor(self, contents, *, filename='Editor.exe', location='apps/Editor.exe'):
        probe, file = self.mock_catalog(contents=contents)
        with patch.object(path_add, 'find_file_pathlib', return_value=location) as search:
            path_add.file_add(filename, 'apps')
        search.assert_called_once_with(filename, 'apps')
        probe.assert_called_once_with('paths.json')
        self.assertEqual(file.call_args_list, [
            call('paths.json', 'r', encoding='utf8'),
            call('paths.json', 'w', encoding='utf8'),
        ])
        return file

    def test_missing_catalog_is_initialized_with_empty_object(self):
        probe, file = self.mock_catalog(exists=False)
        path_add.check_json()
        probe.assert_called_once_with('paths.json')
        file.assert_called_once_with('paths.json', 'w', encoding='utf8')
        self.assert_written_catalog(file, {})

    def test_existing_catalog_is_not_opened_or_reinitialized(self):
        probe, file = self.mock_catalog()
        path_add.check_json()
        probe.assert_called_once_with('paths.json')
        file.assert_not_called()

    def test_adding_first_entry_to_empty_catalog(self):
        file = self.add_editor('{}')
        self.assert_written_catalog(file, {'Editor.exe': 'apps/Editor.exe'})

    def test_adding_entry_preserves_existing_program(self):
        file = self.add_editor('{"Other.exe": "old/Other.exe"}')
        self.assert_written_catalog(file, {
            'Editor.exe': 'apps/Editor.exe',
            'Other.exe': 'old/Other.exe',
        })

    def test_existing_key_is_updated_to_current_path(self):
        file = self.add_editor('{"Editor.exe": "old/Editor.exe"}')
        self.assert_written_catalog(file, {'Editor.exe': 'apps/Editor.exe'})

    def test_invalid_json_is_replaced_by_valid_catalog(self):
        file = self.add_editor('{"Editor.exe":')
        self.assert_written_catalog(file, {'Editor.exe': 'apps/Editor.exe'})

    def test_unicode_program_name_and_path_stay_readable(self):
        file = self.add_editor('{}', filename='Блокнот.exe', location='Программы/Блокнот.exe')
        self.assert_written_catalog(file, {'Блокнот.exe': 'Программы/Блокнот.exe'})
        self.assertIn('Программы/Блокнот.exe', ''.join(args[0] for args, _ in file().write.call_args_list))

    def test_updating_one_entry_preserves_other_entry(self):
        file = self.add_editor('{"Notes.exe": "apps/Notes.exe", "Editor.exe": "old/Editor.exe"}')
        self.assert_written_catalog(file, {
            'Notes.exe': 'apps/Notes.exe',
            'Editor.exe': 'apps/Editor.exe',
        })


class CatalogUseTests(TestCase):
    def setUp(self):
        self.check_json = self.enterContext(patch.object(os_ops, 'check_json'))
        self.read_catalog = self.enterContext(patch.object(
            os_ops, 'open', mock_open(read_data='{"Editor.exe": "apps/Editor.exe"}'), create=True
        ))
        self.search = self.enterContext(patch.object(os_ops, 'search_in_file'))
        self.add_file = self.enterContext(patch.object(os_ops, 'file_add'))
        self.launch = self.enterContext(patch.object(os_ops, 'open_file'))

    def test_existing_program_is_launched_once_without_adding_it(self):
        self.search.return_value = True
        with patch('builtins.input', return_value='editor') as ask:
            os_ops.file_opening()
        self.check_json.assert_called_once_with()
        self.read_catalog.assert_called_once_with('paths.json', 'r', encoding='utf8')
        self.search.assert_called_once_with('paths.json', 'Editor.exe')
        self.launch.assert_called_once_with('apps/Editor.exe')
        self.add_file.assert_not_called()
        ask.assert_called_once()

    def test_declined_addition_does_not_add_or_launch_program(self):
        self.search.return_value = False
        with patch('builtins.input', side_effect=['editor', 'n']) as ask:
            os_ops.file_opening()
        self.search.assert_called_once_with('paths.json', 'Editor.exe')
        self.assertEqual(ask.call_count, 2)
        self.add_file.assert_not_called()
        self.launch.assert_not_called()

    def test_failed_addition_reports_error_without_launching(self):
        self.search.return_value = False
        self.add_file.side_effect = OSError('fixture: inaccessible search path')
        with patch('builtins.input', side_effect=['editor', 'y']), patch('builtins.print') as report:
            os_ops.file_opening()
        self.add_file.assert_called_once_with('Editor.exe', path='C:/')
        self.launch.assert_not_called()
        report.assert_called_once_with('File does not exist')
