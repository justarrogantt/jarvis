from datetime import datetime
from unittest import TestCase
from unittest.mock import call, patch

from tests.support import load_voice_assistant


INTRO = 'Я голосовой ассистент Мира, чем могу вам помочь?'
MORNING = 'Доброе утро, сэр'
DAY = 'Добрый день, сэр'
EVENING = 'Добрый вечер, сэр'
NIGHT = 'Доброй ночи, сэр'


class GreetingsTests(TestCase):
    def setUp(self):
        self.assistant, _ = load_voice_assistant()
        self.speak = self.enterContext(patch.object(self.assistant, 'speak'))
        self.clock = self.enterContext(patch.object(self.assistant, 'datetime'))

    def assert_greeting(self, hour, expected):
        self.clock.now.return_value = datetime(2026, 1, 1, hour)
        self.assistant.greetings()
        self.clock.now.assert_called_once_with()
        self.assertEqual(self.speak.call_args_list, [call(expected), call(INTRO)])

    def test_midnight_is_night(self):
        self.assert_greeting(0, NIGHT)

    def test_last_hour_before_morning_is_night(self):
        self.assert_greeting(5, NIGHT)

    def test_first_morning_hour(self):
        self.assert_greeting(6, MORNING)

    def test_last_morning_hour(self):
        self.assert_greeting(12, MORNING)

    def test_first_daytime_hour(self):
        self.assert_greeting(13, DAY)

    def test_last_daytime_hour(self):
        self.assert_greeting(18, DAY)

    def test_first_evening_hour(self):
        self.assert_greeting(19, EVENING)

    def test_last_evening_hour(self):
        self.assert_greeting(21, EVENING)

    def test_first_night_hour_after_evening(self):
        self.assert_greeting(22, NIGHT)

    def test_last_hour_before_midnight_is_night(self):
        self.assert_greeting(23, NIGHT)

    def test_happy_path_at_typical_hours_for_each_time_of_day(self):
        for hour, description in [(2, NIGHT), (9, MORNING), (15, DAY), (20, EVENING)]:
            with self.subTest(hour=hour):
                self.clock.reset_mock()
                self.speak.reset_mock()
                self.assert_greeting(hour, description)
