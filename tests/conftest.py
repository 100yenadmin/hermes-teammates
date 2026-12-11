"""Package loading and isolated pinned-Hermes fixtures."""
import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
# Run with the Python of a Hermes checkout (its venv), or point HERMES_SOURCE at the checkout to import it from there.
if os.environ.get('HERMES_SOURCE'):
    sys.path.insert(0, os.environ['HERMES_SOURCE'])


def _ambient_board():
    """The board this process would use if no fixture pinned one — resolved before any fixture runs."""
    try:
        from hermes_cli import kanban_db
        return kanban_db.kanban_db_path()
    except Exception:  # a checkout the tests cannot import yet is reported by the tests themselves
        return None


AMBIENT_BOARD = _ambient_board()


@pytest.fixture(scope='session')
def ambient_board():
    """The board the ambient environment points at, captured before any fixture pinned one."""
    return AMBIENT_BOARD


@pytest.fixture(autouse=True)
def hermes_home(monkeypatch, tmp_path):
    monkeypatch.setenv('HERMES_HOME', str(tmp_path / 'hermes'))
    # The board does NOT follow HERMES_HOME. kanban_home() reads HERMES_KANBAN_HOME and otherwise
    # takes the default Hermes root, and _hermes_root_of() prefers that root whenever HERMES_HOME
    # resolves under it — which it does on any host whose TMPDIR sits inside ~/.hermes, so tmp_path
    # still handed tests the operator's live board. Pin the kanban home into the tmp tree and drop
    # every override that outranks it: workspaces_root() and attachments_root() read their own env
    # pins, not the home.
    monkeypatch.setenv('HERMES_KANBAN_HOME', str(tmp_path / 'kanban'))
    for name in ('HERMES_KANBAN_DB', 'HERMES_KANBAN_BOARD', 'HERMES_KANBAN_WORKSPACES_ROOT',
                 'HERMES_KANBAN_ATTACHMENTS_ROOT', 'HERMES_KANBAN_WORKSPACE'):
        monkeypatch.delenv(name, raising=False)


def load_plugin():
    if 'hermes_teammates' not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            'hermes_teammates', PLUGIN_ROOT / '__init__.py',
            submodule_search_locations=[str(PLUGIN_ROOT)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules['hermes_teammates']


# Pytest's package setup otherwise imports the hyphenated root as bare __init__.
# Reuse the explicitly loaded package for that collection-only alias.
sys.modules.setdefault('__init__', load_plugin())


@pytest.fixture
def plugin():
    return load_plugin()


class FakeLifecycle:
    def __init__(self):
        self.requests = []
        self.state = 'RUNNING'
        self.summary = 'done'
        self.fail_launch = False
        self.waits = []
        self.steers = []
        self.cancels = []

    def launch(self, request):
        from agent.subagent_lifecycle import SubagentHandle
        self.requests.append(request)
        if self.fail_launch:
            raise ValueError('launch broke')
        return SubagentHandle(1, request.correlation_id, 'session', request.correlation_id,
                              1.0, 'fake', 'fake-model', 'leaf', 1, 'fake-capability')

    def status(self, handle):
        return SimpleNamespace(state=self.state)

    def wait(self, handle, *, timeout_seconds):
        self.waits.append(timeout_seconds)
        return SimpleNamespace(state=self.state, timed_out=self.state == 'RUNNING')

    def result(self, handle):
        return SimpleNamespace(handle=handle, terminal_state=self.state,
                               ready=self.state in {'SUCCEEDED', 'FAILED', 'INTERRUPTED', 'CANCELLED'}, summary=self.summary,
                               error_message='broken' if self.state == 'FAILED' else None,
                               result_hash='hash', completed_at=3.0)

    def steer(self, handle, text):
        self.steers.append(text)
        return True

    def cancel(self, handle, *, reason):
        self.cancels.append(reason)
        return SimpleNamespace(accepted=True, state='CANCEL_REQUESTED')


@pytest.fixture
def rig(plugin, tmp_path):
    from hermes_teammates.teammates_host import HermesHost
    from hermes_teammates.teammates_service import TeammatesService
    from hermes_teammates.teammates_store import Store
    import sqlite3

    raw = {'teammates': {'worker': {'instructions': 'Be careful'}, 'other': {}},
           'claim_ttl_seconds': 60}
    lifecycle = FakeLifecycle()
    ctx = SimpleNamespace(subagent_lifecycle=lifecycle)
    host = HermesHost(ctx)
    host.spawn_paused = lambda: False
    host.lane_is_profile = lambda lane: False
    host.features = lambda: {'reasoning_effort': False, 'route': None,
                             'steer': 'no', 'follow_up': 'digest'}
    path = tmp_path / 'runs.db'
    def factory():
        return Store(sqlite3.connect(path, timeout=10))
    service = TeammatesService(host, factory, lambda: raw)
    # Most tests drive finalization explicitly; monitor tests opt into the actual thread.
    service.start_monitor = lambda *args: None
    return SimpleNamespace(service=service, host=host, lifecycle=lifecycle, raw=raw, store=factory)


@pytest.fixture
def selected_tree(monkeypatch):
    import subprocess
    from bench.drivers import hermes_cell
    from bench.slice2 import hermes
    tree = Path(os.environ.get('HERMES_SOURCE', str(Path(sys.executable).parents[2])))
    if not (tree / '.venv/bin/python').exists():
        pytest.skip('Hermes venv absent (CI)')
    sha = subprocess.check_output(['git', '-C', str(tree), 'rev-parse', 'HEAD'], text=True).strip()
    # Approved revisions by SHA, whatever the checkout directory is called.
    approved = {'1078a4e5f363472c43a50c6738e47e54eab2940c', '3b63f7b0a4c7beb9eadbce2f15b9da75d01f5065'}
    assert sha in approved, 'Hermes acceptance tree drift'
    monkeypatch.setattr(hermes, 'HERMES', tree)
    monkeypatch.setattr(hermes, 'HERMES_SHA', sha)
    monkeypatch.setattr(hermes_cell, 'HERMES', tree)
    return tree
