import os
import sys
import tempfile
from importlib import import_module
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch


def load_voice_assistant():
    engine = Mock(spec=['getProperty', 'setProperty', 'say', 'runAndWait'])
    engine.getProperty.return_value = [SimpleNamespace(id=str(i)) for i in range(3)]
    dependencies = {
        name: ModuleType(name)
        for name in ('pyttsx3', 'speech_recognition', 'requests', 'wikipedia', 'pywhatkit')
    }
    dependencies['pyttsx3'].init = Mock(return_value=engine)
    with patch.dict(sys.modules, dependencies):
        sys.modules.pop('main', None)
        sys.modules.pop('online_ops', None)
        assistant = import_module('main')
    engine.reset_mock()
    return assistant, engine


class TemporaryCatalog:
    def use_temporary_catalog(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(directory)
        self.catalog = directory / 'paths.json'
        return directory
