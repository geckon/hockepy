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

import requests

from hockepy import nhl
from hockepy.game import Game, GameStatus, GameType, Play


class TestNhl(unittest.TestCase):
    """Tests for hockepy.nhl module."""

    maxDiff = None

    TEST_DATA = 'tests/test_data'

    TIME_FMT = '%Y-%m-%dT%H:%M:%S%z'

    KNOWN_SCHEDULE = {
        '2014-01-01': {'2014-01-01': [
            Game(home='Detroit Red Wings',
                 away='Toronto Maple Leafs',
                 home_score=2,
                 away_score=3,
                 time=datetime.strptime('2014-01-01T18:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=('SO', '65:00', 'Game End')),
            Game(home='Vancouver Canucks',
                 away='Tampa Bay Lightning',
                 home_score=2,
                 away_score=4,
                 time=datetime.strptime('2014-01-02T03:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
        ]},
        '2016-06-01': {'2016-06-01': [
            Game(home='Pittsburgh Penguins',
                 away='San Jose Sharks',
                 home_score=2,
                 away_score=1,
                 time=datetime.strptime('2016-06-02T00:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('OT', '62:35', 'Game End')),
        ]},
        '2016-07-01': None,
        '2017-02-05': {'2017-02-05': [
            Game(home='New York Rangers',
                 away='Calgary Flames',
                 home_score=4,
                 away_score=3,
                 time=datetime.strptime('2017-02-05T19:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
            Game(home='Montréal Canadiens',
                 away='Edmonton Oilers',
                 home_score=0,
                 away_score=1,
                 time=datetime.strptime('2017-02-05T18:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=('SO', '65:00', 'Game End')),
            Game(home='Washington Capitals',
                 away='Los Angeles Kings',
                 home_score=5,
                 away_score=0,
                 time=datetime.strptime('2017-02-05T17:00:00+0000', TIME_FMT),
                 type=GameType.REGULAR,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
        ]},
        '2020-08-02': {'2020-08-02': [
            Game(home='Nashville Predators',
                 away='Arizona Coyotes',
                 home_score=3,
                 away_score=4,
                 time=datetime.strptime('2020-08-02T18:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
            Game(home='Boston Bruins',
                 away='Philadelphia Flyers',
                 home_score=1,
                 away_score=4,
                 time=datetime.strptime('2020-08-02T19:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
            Game(home='Colorado Avalanche',
                 away='St. Louis Blues',
                 home_score=2,
                 away_score=1,
                 time=datetime.strptime('2020-08-02T22:30:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
            Game(home='Toronto Maple Leafs',
                 away='Columbus Blue Jackets',
                 home_score=0,
                 away_score=2,
                 time=datetime.strptime('2020-08-03T00:00:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
            Game(home='Vancouver Canucks',
                 away='Minnesota Wild',
                 home_score=0,
                 away_score=3,
                 time=datetime.strptime('2020-08-03T02:30:00+0000', TIME_FMT),
                 type=GameType.PLAYOFFS,
                 status=GameStatus.FINAL,
                 last_play=('3rd', '60:00', 'Game End')),
        ]}
    }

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

    NO_SCHEDULE_PERIODS = {
        ('2016-07-01', '2016-07-01'),
        ('2016-07-01', '2016-07-31')
        }

    # the "no-goal" final PO game's ID (Dallas Stars @ Buffalo Sabres in 1999)
    NO_GOAL_GAME_ID = 1998030416

    NO_GOAL_PLAY_ITSELF = {
        'periodDescriptor': {'number': 6, 'periodType': 'OT',
                             'maxRegulationPeriods': 3},
        'timeInPeriod': '14:51',
        'typeDescKey': 'goal',
    }

    # Gamecenter now includes shots on goal in addition to these events.
    NO_GOAL_GOALS_AND_PENALTIES = [
        Play('1st', '08:09', 'Goal'),
        Play('2nd', '25:19', 'Penalty'),
        Play('2nd', '30:49', 'Penalty'),
        Play('2nd', '34:28', 'Penalty'),
        Play('2nd', '38:21', 'Goal'),
        Play('2nd', '39:27', 'Penalty'),
        Play('3OT', '114:51', 'Goal'),
    ]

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

    def test01_get_schedule_known_dates(self):
        """Test that schedule can be retrieved and parsed correctly.

        Use dates for which the schedule is known and compare the result
        with expected data.
        """
        for day, day_schedule in self.KNOWN_SCHEDULE.items():
            schedule = nhl.get_schedule(day, day)
            if day_schedule is None:
                self.assertEqual(schedule, None)
            else:
                self.assertEqual(len(day_schedule), len(schedule))
                self.assertEqual(len(day_schedule[day]), len(schedule[day]))
                for game in schedule[day]:
                    self.assertIn(game, day_schedule[day])

    def test02_get_schedule_empty(self):
        """Test that get_schedule() behaves correctly for no games days.

        Use dates that are known for no games played (like off-season)
        and check that get_schedule() returns None as it should.
        """
        for period in self.NO_SCHEDULE_PERIODS:
            schedule = nhl.get_schedule(*period)
            self.assertEqual(schedule, None)

    def test03_wrong_date_format(self):
        """Test that get_schedule() fails graciously for wrong dates."""
        with self.assertRaises(requests.exceptions.HTTPError):
            nhl.get_schedule('2017-48-25', '2017-48-25')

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

    def test06_get_last_play_no_goal(self):
        """Test that get_last_play() returns "No Goal" correctly."""
        play = nhl.get_last_play(self.NO_GOAL_GAME_ID)
        # The shot follows the goal at the same time in gamecenter.
        self.assertEqual(nhl.get_play_tuple(play),
                         Play('3OT', '114:51', 'Shot On Goal'))

    def test07_get_plays(self):
        """Test that all events in the No Goal game parse correctly."""
        plays = nhl.get_plays(self.NO_GOAL_GAME_ID)
        events = [nhl.get_play_tuple(play) for play in plays]
        self.assertIn(Play('3OT', '114:51', 'Shot On Goal'), events)
        self.assertEqual([event for event in events
                          if event.description != 'Shot On Goal'],
                         self.NO_GOAL_GOALS_AND_PENALTIES)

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
