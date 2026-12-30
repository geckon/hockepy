# vim: set fileencoding=utf-8 :

#  ____  ____    ____      ______  ___  ____   _________  ______    ____  ____
# |_   ||   _| .'    `.  .' ___  ||_  ||_  _| |_   ___  ||_   __ \ |_  _||_  _|
#   | |__| |  /  .--.  \/ .'   \_|  | |_/ /     | |_  \_|  | |__) |  \ \  / /
#   |  __  |  | |    | || |         |  __'.     |  _|  _   |  ___/    \ \/ /
#  _| |  | |_ \  `--'  /\ `.___.'\ _| |  \ \_  _| |___/ | _| |_       _|  |_
# |____||____| `.____.'  `._____.'|____||____||_________||_____|     |______|
#

"""
hockepy.commands.today
-----------------------

This module defines class for today command.

This command is very similar to 'schedule' command and it's purpose is
to retrieve and print information about games scheduled for today.
"""

import logging

from hockepy.commands import Schedule, ScheduleBase


class Today(ScheduleBase):
    """Today command.

    Accepts the following arguments:
    """

    _COMMAND = 'today'

    @property
    def description(self):
        """Return the command's short description for user."""
        return 'Print schedule for today.'

    def run(self):
        """Run the command with the given arguments."""
        logging.debug('Running the %r command.', self.command)
        self.args.first_date = self.args.last_date = None
        Schedule(self.args).run()
