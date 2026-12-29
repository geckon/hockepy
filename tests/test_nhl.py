# vim: set fileencoding=utf-8 :

#  ____  ____    ____      ______  ___  ____   _________  ______    ____  ____
# |_   ||   _| .'    `.  .' ___  ||_  ||_  _| |_   ___  ||_   __ \ |_  _||_  _|
#   | |__| |  /  .--.  \/ .'   \_|  | |_/ /     | |_  \_|  | |__) |  \ \  / /
#   |  __  |  | |    | || |         |  __'.     |  _|  _   |  ___/    \ \/ /
#  _| |  | |_ \  `--'  /\ `.___.'\ _| |  \ \_  _| |___/ | _| |_       _|  |_
# |____||____| `.____.'  `._____.'|____||____||_________||_____|     |______|
#

"""
hockepy.nhl module tests
------------------------
"""

import json
import os
import unittest
from datetime import datetime
from unittest.mock import patch

from hockepy import nhl
from hockepy.game import Game, GameStatus, GameType, Play


class TestNhl(unittest.TestCase):
    """Tests for hockepy.nhl module."""

    maxDiff = None

    TEST_DATA = 'tests/test_data'

    TIME_FMT = '%Y-%m-%dT%H:%M:%S%z'

    MOCK_SCHEDULE = {
        '2017-07-04': [
            Game(home='Gotham City Bats',
                 away='Springfield Electrons',
                 home_score=2,
                 away_score=3,
                 time=datetime.strptime('2017-07-04T21:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=None)
        ],
        '2017-07-07': [
            Game(home='Hill Valley Time Travelers',
                 away='Sin City Sinners',
                 home_score=3,
                 away_score=2,
                 time=datetime.strptime('2017-07-08T00:00:00+0000', TIME_FMT),
                 type=GameType.PRESEASON,
                 status=GameStatus.FINAL,
                 last_play=None),
            Game(home='Castle Black Crows',
                 away='Los Santos Gangsters',
                 home_score=0,
                 away_score=4,
                 time=datetime.strptime('2017-07-08T03:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=None),
            Game(home='Shire Halflings',
                 away='Hogsmeade Wizards',
                 home_score=1,
                 away_score=0,
                 time=datetime.strptime('2017-07-07T20:30:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.LIVE,
                 last_play=None),
        ],
        '2017-07-08': [
            Game(home='Smallville Reporters',
                 away='Albuquerque Meths',
                 home_score=6,
                 away_score=6,
                 time=datetime.strptime('2017-07-09T01:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.LIVE,
                 last_play=None),
            Game(home='Asgard Gods',
                 away='Hill Valley Time Travelers',
                 home_score=0,
                 away_score=0,
                 time=datetime.strptime('2017-07-08T21:30:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.SCHEDULED,
                 last_play=None),
            Game(home='Hogsmeade Wizards',
                 away='Gotham City Bats',
                 home_score=0,
                 away_score=0,
                 time=datetime.strptime('2017-07-09T01:30:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.SCHEDULED,
                 last_play=None),
            Game(home='Shire Halflings',
                 away='Springfield Electrons',
                 home_score=0,
                 away_score=0,
                 time=None,
                 type=GameType.PLAYOFFS,
                 status=GameStatus.SCHEDULED,
                 last_play=None),
            Game(home='Twins Freys',
                 away='Winterfell Starks',
                 home_score=0,
                 away_score=0,
                 time=datetime.strptime('2017-07-09T01:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.POSTPONED,
                 last_play=None),
        ]
    }

    # The winning goal in Dallas Stars @ Buffalo Sabres, 1999.
    NO_GOAL_PLAY_ITSELF = {
        'periodDescriptor': {'number': 6, 'periodType': 'OT',
                             'maxRegulationPeriods': 3},
        'timeInPeriod': '14:51',
        'typeDescKey': 'goal',
    }

    MOCK_PLAYS = [
        Play('1st', '00:00', 'Period Start'),
        Play('1st', '00:12', 'Takeaway'),
        Play('1st', '00:21', 'Missed Shot'),
        Play('1st', '00:30', 'Blocked Shot'),
        Play('1st', '00:35', 'Hit'),
        Play('1st', '01:09', 'Shot On Goal'),
        Play('1st', '02:23', 'Goal'),
        Play('1st', '07:15', 'Penalty'),
        Play('1st', '20:00', 'Period End'),
        Play('2nd', '20:23', 'Stoppage'),
        Play('3rd', '60:00', 'Game End'),
        Play('OT', '62:46', 'Game End'),
        Play('3OT', '114:51', 'Goal'),
        Play('SO', '65:00', 'Shot On Goal'),
        Play('2nd', '13:24', 'Goal'),
        Play('SO', '20:00', 'Game End'),
    ]

    def test04_parse_schedule_mock(self):
        """Test that parse_schedule() returns expected values.

        Instead of hitting NHL API, mock JSON file is parsed here.
        """
        sched_path = os.path.join(self.TEST_DATA, 'nhl_mock_schedule.json')
        with open(sched_path) as schedule_file:
            with patch.object(nhl, 'get_last_play', return_value=None):
                schedule = nhl.parse_schedule(json.loads(schedule_file.read()))

        self.assertEqual(len(self.MOCK_SCHEDULE), len(schedule))
        for day in self.MOCK_SCHEDULE:
            self.assertEqual(len(self.MOCK_SCHEDULE[day]), len(schedule[day]))
            for game in schedule[day]:
                self.assertIn(game, self.MOCK_SCHEDULE[day])

    def test05_parse_schedule_empty(self):
        """Test that an empty schedule is correctly parsed."""
        sched_path = os.path.join(self.TEST_DATA, 'nhl_empty_schedule.json')
        with open(sched_path) as schedule_file:
            schedule = nhl.parse_schedule(json.loads(schedule_file.read()))
        self.assertEqual(schedule, None)

    def test08_get_play_tuple_no_goal(self):
        """Test that the no goal play is simplified correctly."""
        expected = Play('3OT', '114:51', 'Goal')
        play = nhl.get_play_tuple(self.NO_GOAL_PLAY_ITSELF)
        self.assertEqual(expected, play)

    def test09_get_play_tuple_mock(self):
        """Test that mock plays are simplified correctly."""
        path = os.path.join(self.TEST_DATA, 'nhl_mock_plays.json')
        with open(path) as plays_file:
            plays = json.loads(plays_file.read())['plays']

        self.assertEqual(len(self.MOCK_PLAYS), len(plays))
        for play, expected in zip(plays, self.MOCK_PLAYS):
            with self.subTest(play=play):
                self.assertEqual(nhl.get_play_tuple(play), expected)
