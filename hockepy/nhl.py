# vim: set fileencoding=utf-8 :

#  ____  ____    ____      ______  ___  ____   _________  ______    ____  ____
# |_   ||   _| .'    `.  .' ___  ||_  ||_  _| |_   ___  ||_   __ \ |_  _||_  _|
#   | |__| |  /  .--.  \/ .'   \_|  | |_/ /     | |_  \_|  | |__) |  \ \  / /
#   |  __  |  | |    | || |         |  __'.     |  _|  _   |  ___/    \ \/ /
#  _| |  | |_ \  `--'  /\ `.___.'\ _| |  \ \_  _| |___/ | _| |_       _|  |_
# |____||____| `.____.'  `._____.'|____||____||_________||_____|     |______|
#

"""
hockepy.nhl
-----------

This module implements access to a subset of NHL API.

These functions are implemented:
- get_schedule() returns games played on specified days.
- parse_schedule() returns Games as parsed from the given JSON schedule
- log_bad_response_msg() logs error message from a bad response from
    the NHL API if possible
- get_status() returns GameStatus for NHL API's statusCode
- get_type() returns GameType for NHL API's gameType
"""

import logging
from collections import OrderedDict
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests

from hockepy.game import Game, GameStatus, GameType, Play

# URL to the NHL API
API_URL = 'https://api-web.nhle.com/v1/'

# API points
FEED_URL = urljoin(API_URL, 'gamecenter/')
SCHEDULE_URL = urljoin(API_URL, 'schedule')

# Date/time used by the API
DATETIME_FMT = '%Y-%m-%dT%H:%M:%SZ'


def log_bad_response_msg(response):
    """Try and log an error message from a bad response.

    If a bad response comes back from the NHL API, there might be
    an error message in it. If it's the case, retrieve and log it if
    possible. Do nothing if not.
    """
    # Do something for bad responses only.
    if response.status_code == requests.codes['ok']:
        return

    try:
        json = response.json()
        msg_number = json.get('messageNumber', None)
        msg = json.get('message', None)
        logging.debug('Bad response from NHL API (HTTP %d): #%s: %s',
                      response.status_code, msg_number, msg)
    except (ValueError, AttributeError):
        logging.debug('Bad response from NHL API (HTTP %d).',
                      response.status_code)


def _get_json(url):
    response = requests.get(url, timeout=15)
    if response.status_code != requests.codes['ok']:
        log_bad_response_msg(response)
        response.raise_for_status()
    return response.json()


def _team_name(team):
    """International teams can have no place or repeat the team name."""
    place = team.get('placeName', {}).get('default', '')
    name = team.get('commonName', {}).get('default', '')
    if place and place != name:
        return f'{place} {name}'.strip()
    return name or team['abbrev']


def _parse_game(game):
    state = game.get('gameScheduleState')
    # A cancelled or postponed game can still have gameState 'FUT'.
    code = state if state in ('PPD', 'CNCL') else game['gameState']
    status = get_status(code)
    gametime = None
    if state != 'TBD' and game.get('startTimeUTC'):
        try:
            gametime = datetime.strptime(game['startTimeUTC'], DATETIME_FMT)
            gametime = gametime.replace(tzinfo=timezone.utc)
        except ValueError as err:
            logging.debug('Unable to parse time: %s', err)

    last_play = None
    if status in (GameStatus.LIVE, GameStatus.FINAL):
        last_play = get_play_tuple(get_last_play(game['id'], fail=False))

    home = game['homeTeam']
    away = game['awayTeam']
    return Game(home=_team_name(home), away=_team_name(away),
                home_score=home.get('score', 0),
                away_score=away.get('score', 0),
                time=gametime, type=get_type(game['gameType']),
                status=status, last_play=last_play)


def parse_schedule(schedule, start_date=None, end_date=None):
    """Return games grouped by schedule date, or None for an empty range."""
    if 'gameWeek' not in schedule:
        return _parse_legacy_schedule(schedule)

    sched = OrderedDict()
    for day in schedule['gameWeek']:
        # Filter dates before fetching play feeds for the whole week.
        date = day['date']
        if start_date and date < start_date:
            continue
        if end_date and date > end_date:
            continue
        if day['games']:
            sched[date] = [_parse_game(game) for game in day['games']]
    return sched or None


def _parse_legacy_schedule(schedule):
    """Support saved responses from the former stats API."""
    if schedule['totalGames'] == 0:
        logging.debug('No games for the period of time.')
        return None

    sched = OrderedDict()
    for day in schedule['dates']:
        games = []
        for game in day['games']:

            # try and parse time
            status_code = game['status']['statusCode']
            if status_code == '8':
                # scheduled but time TBD
                gametime = None
            else:
                try:
                    gametime = datetime.strptime(game['gameDate'],
                                                 DATETIME_FMT)
                    # set timezone (NHL API uses UTC)
                    gametime = gametime.replace(tzinfo=timezone.utc)
                except ValueError as err:
                    logging.debug('Unable to parse time: %s', err)
                    gametime = None

            # retrieve last play
            lastplay = get_last_play(game['gamePk'], False)

            games.append(
                Game(
                    home=game['teams']['home']['team']['name'],
                    away=game['teams']['away']['team']['name'],
                    home_score=game['teams']['home']['score'],
                    away_score=game['teams']['away']['score'],
                    time=gametime,
                    type=get_type(game['gameType']),
                    status=get_status(status_code),
                    last_play=get_play_tuple(lastplay)
                )
            )
        sched[day['date']] = games
        logging.debug('Schedule found: %s', sched)
    return sched


def get_status(status_code):
    """Return GameStatus for the given NHL API's statusCode."""
    if status_code in ('1', '2', '8', 'FUT', 'PRE'):
        # 1 == scheduled
        # 2 == pre-game
        # 8 == scheduled (time TBD)
        return GameStatus.SCHEDULED
    if status_code in ('3', '4', 'LIVE', 'CRIT'):
        # 3 == in progress
        # 4 == in progress - critical
        return GameStatus.LIVE
    if status_code in ('9', 'PPD'):
        # 9 == postponed
        return GameStatus.POSTPONED
    if status_code == 'CNCL':
        return GameStatus.CANCELLED
    if status_code in ('5', '6', '7', 'FINAL', 'OFF', 'OVER'):
        # 5 == game over
        # 6 == final
        # 7 == final
        # (not sure what the difference between 6 and 7 is but 5 is set
        # just after a game ends, 6 soon after that and 7 a few minutes
        # later)
        return GameStatus.FINAL

    raise ValueError(f'Unexpected game status: {status_code!r}.')


def get_type(game_type):
    """Return GameType for the given NHL API's gameType."""
    if game_type in ('PR', 1):
        return GameType.PRESEASON
    if game_type in ('R', 2):
        return GameType.REGULAR
    if game_type in ('P', 3):
        return GameType.PLAYOFFS
    if game_type in ('A', 4):
        return GameType.ALL_STAR
    if game_type in (19, 20):
        return GameType.FOUR_NATIONS
    return GameType.OTHER


def get_schedule(start_date, end_date):
    """Return games played between the given dates.

    Dates must be strings in "YYYY-MM-DD" format. Return games as
    an ordered dictionary where keys are dates and values are lists of
    Game named tuples. Return None if there are no games between
    the given dates.
    """
    logging.info('Retrieving NHL schedule for %s - %s.', start_date, end_date)
    result = OrderedDict()
    cursor = start_date
    while cursor <= end_date:
        page = _get_json(f'{SCHEDULE_URL}/{cursor}')
        result.update(parse_schedule(page, cursor, end_date) or {})
        # During the off-season the next page can be months away.
        next_date = page.get('nextStartDate')
        if not next_date or next_date <= cursor:
            break
        cursor = next_date
    return result or None


def get_plays(game_id, fail=True):
    """Retrieve all plays as provided in the live feed.

    Return list of all plays available in the feed in the format
    provided by the NHL API.
    If it's not possible to retrieve the feed for the given game_id,
    then it depends on fail parameter - if it's True, an exception will
    be raised, otherwise None is returned without an exception.
    """
    logging.info('Retrieving NHL game live feed plays for %s.', game_id)
    try:
        feed = _get_json(f'{FEED_URL}{game_id}/play-by-play')
        if (not isinstance(feed, dict)
                or not isinstance(feed.get('plays'), list)):
            raise ValueError('Missing play list')
        return feed['plays']
    except (requests.RequestException, ValueError) as err:
        if fail:
            raise
        logging.debug('No play feed for game %s: %s', game_id, err)
        return None


def _gamecenter_play(play):
    """Convert a gamecenter event to the elapsed game clock."""
    descriptor = play['periodDescriptor']
    number = descriptor['number']
    kind = descriptor['periodType']
    periods = descriptor.get('maxRegulationPeriods', 3)
    # The three-on-three All-Star format has two ten-minute periods.
    length = 10 if periods == 2 else 20
    offset = length * (number - 1)
    if kind == 'SO':
        period = 'SO'
        # Regular season shootouts follow five minutes of overtime.
        offset = 20 if periods == 2 else 65
    elif kind == 'OT':
        overtime = number - periods
        period = 'OT' if overtime == 1 else f'{overtime}OT'
    else:
        period = {1: '1st', 2: '2nd', 3: '3rd'}.get(number, str(number))

    mins, secs = map(int, play['timeInPeriod'].split(':'))
    description = play['typeDescKey'].replace('-', ' ').title()
    return Play(period, f'{offset + mins:02d}:{secs:02d}', description)


def get_play_tuple(play):
    """Get a play tuple from a play returned by the NHL API or None.

    Return a Play namedtuple for the given play and ignore other
    information about the play provided by the NHL API.
    Return None if the given play is empty or not valid.
    """
    if not play:
        return None

    try:
        if 'about' in play:
            return _legacy_play(play)
        return _gamecenter_play(play)
    except (AttributeError, KeyError, TypeError, ValueError) as err:
        logging.debug('Unable to parse play: %s', err)
        return None


def _legacy_play(play):
    """Convert a play saved from the former stats API."""
    period = play['about']['ordinalNum']

    mins, secs = [int(num) for num in play['about']['periodTime'].split(':')]
    mins = mins + 20 * (play['about']['period'] - 1)
    if period == 'SO':
        # if the "period" is shootout, then it's clear that we're in
        # a regular season and following after a 5 minutes long (not 20)
        # overtime -> subtract 15 minutes from the game time
        mins = mins - 15
    time = f'{mins:02d}:{secs:02d}'

    return Play(period=period, time=time,
                description=play['result']['description'])


def get_last_play(game_id, fail=True):
    """Return the last raw event, or None if no plays are available."""
    plays = get_plays(game_id, fail=fail)
    return plays[-1] if plays else None
