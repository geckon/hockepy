     ____  ____    ____      ______  ___  ____   _________  ______    ____  ____
    |_   ||   _| .'    `.  .' ___  ||_  ||_  _| |_   ___  ||_   __ \ |_  _||_  _|
      | |__| |  /  .--.  \/ .'   \_|  | |_/ /     | |_  \_|  | |__) |  \ \  / /
      |  __  |  | |    | || |         |  __'.     |  _|  _   |  ___/    \ \/ /
     _| |  | |_ \  `--'  /\ `.___.'\ _| |  \ \_  _| |___/ | _| |_       _|  |_
    |____||____| `.____.'  `._____.'|____||____||_________||_____|     |______|

_(pronounced like hockey-py so probably something like_ /ˈhɑː.kipaɪ/_)_

[![CI](https://github.com/geckon/hockepy/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/geckon/hockepy/actions/workflows/ci.yml)
[![Codacy Badge](https://app.codacy.com/project/badge/Grade/19dbf594115b4b1c8f9fe621daaa09da)](https://app.codacy.com/gh/geckon/hockepy/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_grade)
[![CodeQL](https://github.com/geckon/hockepy/actions/workflows/codeql.yml/badge.svg?branch=master)](https://github.com/geckon/hockepy/actions/workflows/codeql.yml)
[![Updates](https://pyup.io/repos/github/geckon/hockepy/shield.svg)](https://pyup.io/repos/github/geckon/hockepy/)

## Installation

```
pip install hockepy
```

Requires Python 3.11 or later. CI covers CPython 3.11 through 3.15.

## Development and CI

Install Poetry 2.5.1 (the version used to generate `poetry.lock`), then run:

```sh
poetry install
poetry run make ci
```

`make ci` runs Bandit, pycodestyle, `pylint-error` and the offline unit tests.
Full `make pylint` remains an optional diagnostic because the project has
existing lint warnings. GitHub Actions runs these checks on pull requests
and pushes to `master`, replacing Travis CI.

Offline tests use fixtures and mocked HTTP responses in `tests/test_*.py`.
The five existing live NHL API tests are in `tests/live_*.py` and run separately:

```sh
poetry run make test
poetry run make test-integration
```

Keep new network-dependent tests under the `live_*.py` naming convention so
the default test run stays offline. The live API job runs on PRs and pushes
without failing the overall CI workflow when the external service fails.
Weekly and manually dispatched CI runs treat integration failures as errors.
The separate job's logs retain failures for investigation; do not make that
job a required PR check.

CI also builds a wheel and source distribution, checks their metadata and
installs each in a clean environment outside the source tree. Release
publishing uses this same reusable build workflow. Only a published GitHub
release triggers the separate PyPI upload job, which still requires the
existing `PYPI_API_TOKEN` secret. PRs and ordinary pushes never publish.
The package version in `pyproject.toml` must be updated before releasing a
version already present on PyPI.

To validate distributions locally without publishing:

```sh
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
```

## CLI utility

The main purpose of `hockepy` is to provide a command line utility for geeky
hockey fans. The easiest way to discover the features currently implemented is
to display help:

      $ hockepy -h
    usage: hocke.py [-h] [-D] [-v] {today,schedule} ...

    positional arguments:
      {today,schedule}

    optional arguments:
      -h, --help        show this help message and exit
      -D, --debug       turn debug output on
      -v, --verbose     turn verbose output on

Subcommands also support `-h` option:

    $ hockepy schedule -h
    usage: hocke.py schedule [-h] [--home-first] [--utc]
                               [first_date] [last_date]

    positional arguments:
      first_date    first date to get schedule for
      last_date     last date to get schedule for

    optional arguments:
      -h, --help    show this help message and exit
      --home-first  print the home team first
      --utc         print times in UTC instead of local time

Bear in mind that the actual help may differ as this listing won't necessarily
be updated with any feature addition/change.

### Configuration

You can highlight your favorite team using a configuration file called
`.hockepy.conf` (an example is included in the repository):

```
highlight_teams = [
    "Boston Bruins",
    "Pittsburgh Penguins",
]
```

The file can be placed in the current working directory, your home directory or
in a directory specified by HOCKEPY_CONF_DIR (hockepy checks in that order).

## NHL API

Another goal is to offer a Python interface to a subset of NHL API. Other
leagues may or may not be added as well but the main plan is to support NHL for
now.

`hockepy schedule 2024-06-24 2024-06-30 --utc` shows the requested date
range using the [weekly NHL schedule](https://api-web.nhle.com/v1/schedule/2024-06-24).
Dates are inclusive and follow the league schedule, even for games starting
after midnight UTC.

`get_plays` and `get_last_play` return raw
[gamecenter events](https://api-web.nhle.com/v1/gamecenter/2023030417/play-by-play).
Use `get_play_tuple` to get the period, elapsed time and event type. The
new feed provides event keys in place of the old prose descriptions.
`parse_schedule` and `get_play_tuple` accept only the current weekly schedule
and gamecenter formats. Saved responses from the former stats API are no
longer supported; callers must migrate their stored data.

Please note that any usage of the API (and therefore usage of `hockepy` as
well) is likely subject to
[NHL Terms of Service](https://www.nhl.com/info/terms-of-service).
