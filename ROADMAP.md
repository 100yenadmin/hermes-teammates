# Roadmap

Maintenance ended on 25 December 2026. [1.8.0](https://github.com/100yenadmin/hermes-teammates/releases/latest)
(14 November 2026) is the last release, and nothing further is planned.

## Which Hermes versions work

- **0.21.4 through 1.2.** We last ran the test suite on Hermes 1.0.8 and 1.1.0 (December 2026) and found no fault in
  the plugin itself; the few failures were in our tests. Hermes 1.2 isn't out yet, but its plugin guide says the
  older module names Teammates uses stay supported through 1.2.
- **From 1.3: check before you upgrade.** Hermes may remove those names. Teammates would still load and show no
  error, but a call could keep waiting after you press stop, and a pause on starting subagents would be ignored. See
  [#157](https://github.com/100yenadmin/hermes-teammates/issues/157).

## What to use instead

- **Quick parallel work:** Hermes' built-in `delegate_task`.
- **Longer work you want to track and approve:** Hermes' own Kanban board, with cards assigned to Hermes profiles.

## Not going ahead

These ideas were planned or parked, and won't be built here: a proof check before Review (#103), lessons carried into
later runs (#109), a Hermes Desktop pane (#108), a proof run on the API server (#147), structured outputs (#105),
per-run budgets (#107), extra lifecycle details (#77), public Kanban modules (#12), and the benchmark follow-ups (#20,
#37, #46, #47, #48, #67). A test-order bug that never affected users (#138) also stays as it is.

The code is MIT licensed, so you're welcome to fork it and take any of these further.

## Shipped

Every release is in the [CHANGELOG](CHANGELOG.md) and on the
[milestones page](https://github.com/100yenadmin/hermes-teammates/milestones?state=closed). The most recent:
1.8.0 bundled the `teammates-workflow` skill, 1.7.0 added opt-in completion notices (#7), and 1.6.0 let you
choose the board.
