"""Offline tests of the weekly schedule and gamecenter API."""

import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, call, patch

import requests

from hockepy import nhl
from hockepy.commands.schedule import Schedule
from hockepy.game import GameStatus, GameType, Play


def game(**values):
    """A scheduled game without a score or play-by-play feed yet."""
    item = {
        'id': 123,
        'gameState': 'FUT',
        'gameScheduleState': 'OK',
        'gameType': 2,
        'startTimeUTC': '2024-01-04T01:00:00Z',
        'homeTeam': {'placeName': {'default': 'New York'},
                     'commonName': {'default': 'Rangers'}},
        'awayTeam': {'placeName': {'default': 'Montréal'},
                     'commonName': {'default': 'Canadiens'}},
    }
    item.update(values)
    return item


def response(data):
    """A successful JSON response."""
    return Mock(status_code=200, json=Mock(return_value=data))


def play(number, kind, elapsed, event, periods=3):
    """A play, using the same keys as gamecenter."""
    return {'periodDescriptor': {'number': number, 'periodType': kind,
                                 'maxRegulationPeriods': periods},
            'timeInPeriod': elapsed, 'typeDescKey': event}


class TestWeeklySchedule(unittest.TestCase):
    """Date selection, game mapping and optional feed data."""

    @patch('hockepy.nhl.requests.get')
    def test_range(self, get):
        """Filter the last page before fetching any play-by-play data."""
        get.side_effect = [
            response({'gameWeek': [
                {'date': '2024-01-03', 'games': [game()]},
                {'date': '2024-01-04', 'games': []}],
                'nextStartDate': '2024-01-10'}),
            response({'gameWeek': [
                {'date': '2024-01-10', 'games': [game(gameType=1)]},
                {'date': '2024-01-11', 'games': [game(gameState='OFF')]}],
                'nextStartDate': '2024-01-17'}),
        ]
        schedule = nhl.get_schedule('2024-01-03', '2024-01-10')
        self.assertEqual(list(schedule), ['2024-01-03', '2024-01-10'])
        self.assertEqual(get.call_args_list, [
            call('https://api-web.nhle.com/v1/schedule/2024-01-03',
                 timeout=15),
            call('https://api-web.nhle.com/v1/schedule/2024-01-10',
                 timeout=15)])
        first = schedule['2024-01-03'][0]
        self.assertEqual(first.time, datetime(2024, 1, 4, 1,
                                              tzinfo=timezone.utc))
        self.assertEqual(first.home, 'New York Rangers')
        self.assertEqual(first.away, 'Montréal Canadiens')
        self.assertEqual(first.type, GameType.REGULAR)
        self.assertEqual(first.status, GameStatus.SCHEDULED)
        self.assertEqual(first.home_score, 0)
        self.assertIsNone(first.last_play)
        self.assertEqual(schedule['2024-01-10'][0].type, GameType.PRESEASON)

    @patch('hockepy.nhl.requests.get')
    def test_empty_and_nonadvancing(self, get):
        """A repeated cursor must not cause another request."""
        get.return_value = response({'gameWeek': [
            {'date': '2024-01-03', 'games': []}],
            'nextStartDate': '2024-01-03'})
        self.assertIsNone(nhl.get_schedule('2024-01-03', '2024-01-14'))
        get.assert_called_once()

    @patch('hockepy.nhl.requests.get')
    def test_postponed_and_tbd(self, get):
        """Neither postponed nor tentative games need a play feed."""
        scheduled = game(gameScheduleState='TBD')
        postponed = game(gameScheduleState='PPD')
        day = {'date': '2024-01-03', 'games': [scheduled, postponed]}
        games = nhl.parse_schedule({'gameWeek': [day]})[day['date']]
        self.assertIsNone(games[0].time)
        self.assertEqual(games[1].status, GameStatus.POSTPONED)
        get.assert_not_called()

    @patch('hockepy.nhl.requests.get')
    def test_cancelled_game(self, get):
        """A cancelled game can still have a future game state."""
        item = game(id=2024010044, gameType=1, gameState='FUT',
                    gameScheduleState='CNCL')
        day = {'date': '2024-10-07', 'games': [item]}
        result = nhl.parse_schedule({'gameWeek': [day]})[day['date']][0]
        self.assertEqual(str(result.status), 'cancelled')
        self.assertEqual(result.status, GameStatus.CANCELLED)
        self.assertIsNone(result.last_play)
        score = Schedule.get_score_txt(result, '{away}:{home}')
        self.assertEqual(score.strip(), '')
        get.assert_not_called()

    def test_four_nations(self):
        """The preliminary games and final share the same display code."""
        for game_type in (19, 20):
            with self.subTest(game_type=game_type):
                result = nhl.get_type(game_type)
                self.assertEqual(result, GameType.FOUR_NATIONS)
                self.assertEqual(str(result), '4N')

    def test_team_names(self):
        """Exhibition and national teams need no extra place prefix."""
        stars = game(gameType=4)
        stars['homeTeam'] = {'placeName': {'default': 'Team McDavid'},
                             'commonName': {'default': 'Team McDavid'}}
        nations = game(gameType=19)
        nations['awayTeam'] = {'placeName': {'default': ''},
                               'commonName': {'default': 'Sweden'}}
        day = {'date': '2024-01-03', 'games': [stars, nations]}
        games = nhl.parse_schedule({'gameWeek': [day]})[day['date']]
        self.assertEqual(games[0].home, 'Team McDavid')
        self.assertEqual(games[0].type, GameType.ALL_STAR)
        self.assertEqual(games[1].away, 'Sweden')
        self.assertEqual(games[1].type, GameType.FOUR_NATIONS)

    @patch('hockepy.nhl.requests.get')
    def test_live(self, get):
        """Return the last play of a game in progress."""
        get.return_value = response({'plays': [
            play(1, 'REG', '00:00', 'period-start'),
            play(2, 'REG', '03:24', 'shot-on-goal')]})
        item = game(gameState='CRIT', gameType=3)
        item['awayTeam']['score'] = 2
        item['homeTeam']['score'] = 1
        day = {'date': '2024-01-03', 'games': [item]}
        result = nhl.parse_schedule({'gameWeek': [day]})[day['date']][0]
        self.assertEqual(result.last_play, Play('2nd', '23:24',
                                                'Shot On Goal'))
        self.assertEqual(result.status, GameStatus.LIVE)
        self.assertEqual(result.type, GameType.PLAYOFFS)
        self.assertEqual((result.away_score, result.home_score), (2, 1))
        get.assert_called_once_with(
            'https://api-web.nhle.com/v1/gamecenter/123/play-by-play',
            timeout=15)

    @patch('hockepy.nhl.requests.get')
    def test_missing_feed(self, get):
        """A feed timeout must not prevent displaying the score."""
        get.side_effect = requests.Timeout()
        day = {'date': '2024-01-03', 'games': [game(gameState='OFF')]}
        result = nhl.parse_schedule({'gameWeek': [day]})[day['date']][0]
        self.assertEqual(result.status, GameStatus.FINAL)
        self.assertIsNone(result.last_play)
        text = Schedule.get_score_txt(result, '{away}:{home}')
        self.assertEqual(text.strip(), '0:0')
        with self.assertRaises(requests.Timeout):
            nhl.get_plays(123)

    @patch('hockepy.nhl.requests.get')
    def test_empty_feed(self, get):
        """There is no current play before the first event."""
        get.return_value = response({'plays': []})
        self.assertIsNone(nhl.get_last_play(123))

    @patch('hockepy.nhl.requests.get')
    def test_incomplete_feed(self, get):
        """Missing events should leave the schedule usable."""
        get.return_value = response({})
        self.assertIsNone(nhl.get_last_play(123, fail=False))
        with self.assertRaises(ValueError):
            nhl.get_plays(123)
        get.return_value = response({'plays': [{'eventId': 123}]})
        self.assertIsNone(nhl.get_play_tuple(nhl.get_last_play(123)))


class TestGamecenter(unittest.TestCase):
    """Period labels and elapsed times."""

    def test_overtime(self):
        """A playoff overtime is twenty minutes long."""
        event = play(6, 'OT', '14:51', 'goal')
        self.assertEqual(nhl.get_play_tuple(event),
                         Play('3OT', '114:51', 'Goal'))

    def test_shootout(self):
        """Regular games and short All-Star games have different clocks."""
        event = play(5, 'SO', '00:00', 'game-end')
        self.assertEqual(nhl.get_play_tuple(event),
                         Play('SO', '65:00', 'Game End'))
        event = play(3, 'SO', '00:00', 'game-end', periods=2)
        self.assertEqual(nhl.get_play_tuple(event),
                         Play('SO', '20:00', 'Game End'))
