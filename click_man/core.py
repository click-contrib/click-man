"""
click-man - Generate man pages for click application
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This module implements the core functionality to
generate man pages for entire click applications.

:copyright: (c) 2016 by Timo Furrer.
:license: MIT, see LICENSE for more details.
"""

import os
from inspect import cleandoc

import click

from .man import ManPage


def get_short_help_str(command, limit=45):
    """
    Gets short help for the command or makes it by shortening the long help string.
    """
    return (
        command.short_help
        or command.help
        and click.utils.make_default_short_help(command.help, limit)
        or ''
    )


def generate_man_page(ctx, version=None, date=None):
    """
    Generate documentation for the given command.

    :param click.Context ctx: the click context for the
        cli application.
    :param str version: The version information to include in the man page.
    :param str date: The date information to include in the man page.

    :returns: the generate man page from the given click Context.
    :rtype: str
    """
    return _generate_man_page(ctx, _get_commands(ctx), version, date)


def _get_commands(ctx):
    group = ctx.command
    # Preserve registration order when discovery hasn't been customized.
    if not hasattr(group, 'list_commands') or (
        type(group).list_commands is click.Group.list_commands
        and type(group).get_command is click.Group.get_command
    ):
        return getattr(group, 'commands', {})

    # Skip aliases back to this path, but keep aliases in sibling groups.
    ancestors = []
    parent = ctx
    while parent is not None:
        ancestors.append(parent.command)
        parent = parent.parent

    commands = {}
    with ctx.scope(cleanup=False):
        for name in group.list_commands(ctx):
            command = group.get_command(ctx, name)
            if command is None or command.hidden:
                continue
            if not any(command is item for item in ancestors):
                commands[name] = command
    return commands


def _generate_man_page(ctx, commands, version, date):
    # Create man page with the details from the given context
    man_page = ManPage(ctx.command_path)
    man_page.version = version
    man_page.short_help = get_short_help_str(ctx.command)
    man_page.description = cleandoc(ctx.command.help)
    man_page.synopsis = ' '.join(ctx.command.collect_usage_pieces(ctx))
    man_page.options = [
        x.get_help_record(ctx)
        for x in ctx.command.params
        if isinstance(x, click.Option) and not getattr(x, 'hidden', False)
    ]

    if date:
        man_page.date = date

    if commands:
        man_page.commands = [
            (k, get_short_help_str(v)) for k, v in commands.items()
        ]

    return str(man_page)


def write_man_pages(
    name,
    cli,
    parent_ctx=None,
    version=None,
    target_dir=None,
    date=None,
):
    """
    Generate man page files recursively
    for the given click cli function.

    :param str name: the cli name
    :param cli: the cli instance
    :param click.Context parent_ctx: the parent click context
    :param str target_dir: the directory where the generated
                           man pages are stored.
    :param date: the date to include in the header
    """
    ctx = click.Context(cli, info_name=name, parent=parent_ctx)

    commands = _get_commands(ctx)
    man_page = _generate_man_page(ctx, commands, version, date)
    path = '{0}.1'.format(ctx.command_path.replace(' ', '-'))
    if target_dir:
        path = os.path.join(target_dir, path)

    with open(path, 'w+') as f:
        f.write(man_page)

    for name, command in commands.items():
        # Since Click 7.0, we have been able to mark commands as hidden
        if command.hidden:
            # Do not write a man page for a hidden command
            continue

        write_man_pages(
            name,
            command,
            parent_ctx=ctx,
            version=version,
            target_dir=target_dir,
            date=date,
        )
