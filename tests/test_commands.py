# vim: set fileencoding=utf-8 :

#  ____  ____    ____      ______  ___  ____   _________  ______    ____  ____
# |_   ||   _| .'    `.  .' ___  ||_  ||_  _| |_   ___  ||_   __ \ |_  _||_  _|
#   | |__| |  /  .--.  \/ .'   \_|  | |_/ /     | |_  \_|  | |__) |  \ \  / /
#   |  __  |  | |    | || |         |  __'.     |  _|  _   |  ___/    \ \/ /
#  _| |  | |_ \  `--'  /\ `.___.'\ _| |  \ \_  _| |___/ | _| |_       _|  |_
# |____||____| `.____.'  `._____.'|____||____||_________||_____|     |______|
#

"""
hockepy.commands module tests
------------------------
"""

import abc
import argparse
import contextlib
import io
import unittest

from hockepy import commands


class TestCommands(unittest.TestCase):
    """Tests for hockepy.commands module.
    """

    def test01_command_registration(self):
        """Test that commands are properly registered."""

        # pylint: disable=W0612
        # (ignore unused-variable DummyCommand)
        class DummyCommand(commands.BaseCommand):
            """Dummy command.
            """

            _COMMAND = 'dummy_command'

            @property
            def description(self):
                pass

            @classmethod
            def register_parser(cls, subparsers):
                pass

            def run(self):
                pass

        self.assertIn('dummy_command',
                      commands.BaseCommand.get_commands())

    def test02_abstract_command_registration(self):
        """Test that abstract commands are not registered."""

        # pylint: disable=W0612
        # (ignore unused-variable AbstractDummyCommand)
        class AbstractDummyCommand(commands.BaseCommand, is_abstract=True):
            """Dummy abstract command.
            """

            _COMMAND = 'abstract_dummy_command'

            @property
            def description(self):
                pass

            @classmethod
            def register_parser(cls, subparsers):
                pass

            def run(self):
                pass

        self.assertNotIn('abstract_dummy_command',
                         commands.BaseCommand.get_commands())

    def test03_schedule_base_not_registered(self):
        """Test that ScheduleBase is excluded from registered commands."""
        registered = commands.BaseCommand.get_commands()
        self.assertNotIn(commands.ScheduleBase.command, registered)
        self.assertNotIn(commands.ScheduleBase, registered.values())
        self.assertIn('schedule', registered)
        self.assertIn('today', registered)

    @staticmethod
    def _build_parser():
        """Build an argument parser with schedule and today commands."""
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers(dest='command_name')
        commands.Schedule.register_parser(subparsers)
        commands.Today.register_parser(subparsers)
        return parser

    def test04_schedule_parser_options(self):
        """Test that schedule parses shared options and optional dates."""
        parser = self._build_parser()

        defaults = parser.parse_args(['schedule'])
        self.assertIsNone(defaults.first_date)
        self.assertIsNone(defaults.last_date)
        self.assertFalse(defaults.home_first)
        self.assertFalse(defaults.utc)

        args = parser.parse_args([
            'schedule', '2026-12-30', '2026-12-31', '--home-first', '--utc',
        ])
        self.assertEqual(args.first_date, '2026-12-30')
        self.assertEqual(args.last_date, '2026-12-31')
        self.assertTrue(args.home_first)
        self.assertTrue(args.utc)

    def test05_today_parser_options(self):
        """Test that today inherits shared options and rejects dates."""
        parser = self._build_parser()

        defaults = parser.parse_args(['today'])
        self.assertFalse(defaults.home_first)
        self.assertFalse(defaults.utc)

        args = parser.parse_args(['today', '--home-first', '--utc'])
        self.assertTrue(args.home_first)
        self.assertTrue(args.utc)

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(['today', '2026-12-30'])

    def test06_shared_parent_parsers_inheritance(self):
        """Test that subclasses reuse parent_parsers from abstract bases."""
        class SharedBase(commands.BaseCommand, abc.ABC, is_abstract=True):
            """Dummy abstract base command with a shared option."""

            @classmethod
            def parent_parsers(cls):
                """Return a parent parser with a shared --flag option."""
                shared = argparse.ArgumentParser(add_help=False)
                shared.add_argument('--flag', action='store_true')
                return [*super().parent_parsers(), shared]

        class SharedChild(SharedBase):
            """Dummy concrete command inheriting SharedBase options."""

            _COMMAND = 'shared_child_test'

            @property
            def description(self):
                """Return dummy description."""
                return 'dummy'

            def run(self):
                """No-op run implementation."""

        self.addCleanup(
            commands.BaseCommand.get_commands().pop,
            'shared_child_test',
            None,
        )

        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers(dest='command_name')
        SharedChild.register_parser(subparsers)

        self.assertFalse(parser.parse_args(['shared_child_test']).flag)
        self.assertTrue(
            parser.parse_args(['shared_child_test', '--flag']).flag
        )
