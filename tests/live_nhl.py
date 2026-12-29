"""Live NHL API tests; run explicitly with make test-integration."""

import unittest
from datetime import datetime

import requests

from hockepy import nhl
from hockepy.game import Game, GameStatus, GameType, Play


class TestNhlLive(unittest.TestCase):
    """Check real schedule and play responses from the NHL API."""

    maxDiff = None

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

    NO_SCHEDULE_PERIODS = {
        ('2016-07-01', '2016-07-01'),
        ('2016-07-01', '2016-07-31')
        }

    # Dallas Stars @ Buffalo Sabres, 1999.
    NO_GOAL_GAME_ID = 1998030416

    # Gamecenter also includes shots on goal; the test checks these separately.
    NO_GOAL_GOALS_AND_PENALTIES = [
        Play('1st', '08:09', 'Goal'),
        Play('2nd', '25:19', 'Penalty'),
        Play('2nd', '30:49', 'Penalty'),
        Play('2nd', '34:28', 'Penalty'),
        Play('2nd', '38:21', 'Goal'),
        Play('2nd', '39:27', 'Penalty'),
        Play('3OT', '114:51', 'Goal'),
    ]

    def test01_get_schedule_known_dates(self):
        """
        Test that schedule can be retrieved and parsed correctly.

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
        """
        Test that get_schedule() behaves correctly for no games days.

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
