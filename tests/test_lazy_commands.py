"""Man pages for commands discovered through Click's group API (#14)."""

import click

from click_man.core import generate_man_page, write_man_pages


def test_lazy_commands(tmp_path):
    lookups = []

    class LazyGroup(click.Group):
        def list_commands(self, ctx):
            assert click.get_current_context() is ctx
            return ['show', 'missing', 'internal']

        def get_command(self, ctx, name):
            assert click.get_current_context() is ctx
            lookups.append((ctx.command_path, name))
            if name != 'missing':
                return click.Command(
                    'impl', help='Show a record.', hidden=name == 'internal'
                )

    group = LazyGroup('records', help='Manage records.')
    write_man_pages('records', group, target_dir=tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == [
        'records-show.1',
        'records.1',
    ]
    page = (tmp_path / 'records.1').read_text()
    assert 'records-show(1)' in page
    assert 'Show a record.' in page
    assert 'internal' not in page
    assert 'missing' not in page
    assert lookups == [
        ('records', 'show'),
        ('records', 'missing'),
        ('records', 'internal'),
    ]


def test_command_collection():
    group = click.Group('source')
    group.add_command(click.Command('show', help='Show a record.'))
    cli = click.CommandCollection('records', sources=[group], help='Records.')
    page = generate_man_page(click.Context(cli, info_name='records'))
    assert 'records-show(1)' in page


def test_inherited_group_registration_order():
    class StaticGroup(click.Group):
        pass

    group = StaticGroup('records', help='Manage records.')
    group.add_command(click.Command('show', help='Show a record.'))
    group.add_command(click.Command('add', help='Add a record.'))
    page = generate_man_page(click.Context(group, info_name='records'))
    assert page.index('records-show(1)') < page.index('records-add(1)')


def test_recursive_alias(tmp_path):
    class RecursiveGroup(click.Group):
        def list_commands(self, ctx):
            assert ctx.parent is None
            return ['alias']

        def get_command(self, ctx, name):
            return self

    group = RecursiveGroup('records', help='Manage records.')
    write_man_pages('records', group, target_dir=tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == ['records.1']
    assert 'records-alias(1)' not in (tmp_path / 'records.1').read_text()
