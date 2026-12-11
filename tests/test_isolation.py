"""Every Kanban surface a test can touch resolves inside the fixture's tmp tree, never the live one.

The board is not derived from HERMES_HOME. kanban_home() reads HERMES_KANBAN_HOME and otherwise takes
the default Hermes root, and _hermes_root_of() prefers that root whenever HERMES_HOME resolves *under*
it — true on any host whose TMPDIR lives inside ~/.hermes. So a fixture that pinned only HERMES_HOME
handed the suite the operator's real board and wrote fixture cards into the live queue.
"""
import os
import sqlite3
from pathlib import Path

import pytest


RESOLVERS = ('kanban_db_path', 'workspaces_root', 'attachments_root', 'worker_logs_dir')
AMBIENT_OVERRIDES = ('HERMES_KANBAN_DB', 'HERMES_KANBAN_BOARD', 'HERMES_KANBAN_WORKSPACES_ROOT',
                     'HERMES_KANBAN_ATTACHMENTS_ROOT', 'HERMES_KANBAN_WORKSPACE')


@pytest.mark.parametrize('resolver', RESOLVERS)
def test_every_kanban_surface_lands_in_the_isolated_home(plugin, ambient_board, resolver):
    from hermes_cli import kanban_db
    pinned = os.environ.get('HERMES_KANBAN_HOME', '')
    assert pinned, 'the autouse fixture never pinned HERMES_KANBAN_HOME'
    assert Path(pinned).resolve() != Path(ambient_board).parent.resolve(), \
        'the fixture pinned the live kanban home'
    resolved = str(getattr(kanban_db, resolver)())
    assert resolved.startswith(pinned + os.sep), (resolver, resolved, pinned)


@pytest.mark.parametrize('name', AMBIENT_OVERRIDES)
def test_the_ambient_kanban_overrides_are_dropped(plugin, name):
    """A dispatcher or worker shell carries these; a survivor outranks the pinned home."""
    assert name not in os.environ, name


def _probe_rows(path):
    if path is None or not path.exists():
        return 0
    conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    try:
        return conn.execute('select count(*) from tasks where title = ? and body = ?',
                            ('Isolation probe', 'probe')).fetchone()[0]
    finally:
        conn.close()


def test_a_card_created_by_a_test_never_reaches_the_ambient_board(rig, ambient_board):
    """The write path, not just the resolver: the live board's row count must not move."""
    from hermes_cli import kanban_db
    before = _probe_rows(ambient_board)
    with rig.host.connection() as conn:
        card = rig.host.kanban.create_task(conn, title='Isolation probe', body='probe', assignee='teammates')
    leaked = _probe_rows(ambient_board) - before
    assert leaked == 0, f'{leaked} card(s) the suite created landed on the live board at {ambient_board}'
    pinned = os.environ.get('HERMES_KANBAN_HOME', '')
    assert pinned, 'the autouse fixture never pinned HERMES_KANBAN_HOME'
    isolated = kanban_db.kanban_db_path()
    assert card.startswith('t_')
    assert str(isolated).startswith(pinned + os.sep), isolated
    assert str(isolated) != str(ambient_board), 'the fixture left the process pointing at the live board'
    assert _probe_rows(isolated) == 1, 'the card did not land in the isolated board'
