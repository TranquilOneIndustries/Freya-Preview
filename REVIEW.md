# Reviewing Freya's public preview

## Verification

The Linux reference run used Python 3.12.16 and SQLite 3.55.0 with FTS5. The example completed with four audit events. The full preview suite passed **394 tests with zero skips**, including 25 reply-session tests.

From the checkout root, record your environment and run one area or the full suite.

```sh
git rev-parse --short HEAD
python -c "import platform, sqlite3; print(platform.system(), platform.python_version(), sqlite3.sqlite_version)"
python -B -m unittest discover -s tests -p "test_reply_session.py"
python -B -m unittest discover -s tests -p "test_origin_process_loss.py"
python -B -m unittest discover -s tests -p "test_handback_accounting.py"
python -B -m unittest discover -s tests
```

The repository index check requires a Git checkout. A downloaded source archive skips it. Linux-specific checks may skip on other platforms. Include the skip count in your report.

### Reply delivery contract

[ReplySession](freya/memory/reply_session.py) accepts a keyword-only `session_live` callback. Bind it to the original authenticated grant. It must return the boolean `True` only while that exact grant is valid. Keep it fast, local, thread-safe and free of UI or turn callbacks. The worker may invoke it under its turn lock. The host still owns authentication and the original ledger revision.

- Call `check_idle()` from the UI timer, including while a turn is running. A busy session returns false. Check `protection_lost` to distinguish withdrawal from ordinary busy state.
- A failed lookup, exception or ambiguous response invalidates the session. The worker records the loss and the UI clears its views when it next checks. A new grant needs a new session.
- Call `turn.check()` before work and `turn.commit()` at the commit boundary. Deliver and finish on the consumer thread. A completed action cannot be reversed by hiding its reply.
- Omitting the callback keeps the original ledger-only behavior. A client must supply a live authority check to get session withdrawal handling. The library cannot observe a change that goes undetected by the authority between checks.

## Contributing a finding

1. Choose a [review task](README.md#where-help-would-make-a-difference). Reproduce it with a temporary directory and synthetic input.
2. Use the repository's **Issues** tab to report a problem. Include the details below. Remove private information from tracebacks. Share only a minimal, redacted failure.
3. For a proposed change, branch from `main` and select **main** as the pull request base. Include the smallest regression test, the fix and the command that verified it. Keep existing checks intact. No deployment, device enrollment or paid service is required.

```text
Branch and short commit
Operating system, Python and SQLite versions
Command and synthetic input
Order of events
Expected behavior
Observed behavior
Tests passed, failed and skipped
```

The preview has no selected open-source license. Check with the project maintainers before reuse or redistribution.

## Preview layout

The preview uses a flat Python package layout, a standalone example and an integration test. The example always supplies temporary storage. Empty package markers simplify discovery.

## Boundaries

- The single local principal in the example is suitable for a disposable demonstration. Multi-user enrollment and real device authentication are outside its scope.
- Recovery, capacity and release review modules rely on the caller to supply trustworthy authority and evidence. The examples do not authorize real machines.
- Large catalogs can make per-segment cleanup expensive. Audit verification currently reads the event history into memory. Benchmark these paths against representative workloads before scaling up.
- Test results describe this subset. They do not establish readiness of the full Windows build.

## Sharing checklist

1. Review source provenance, copyright and attribution before public release. No license grant is implied. Keep this preview separate from private development history.
2. Review every staged path, including documentation, CI and commit metadata. Run an independent secret scan on the complete history before publishing. Keep credentials, personal context, transcripts, device identifiers, media, runtime stores and machine settings outside Git.
3. Run the demo and full suite from a clean clone. Investigate failures and record skipped cases. Use only synthetic fixtures in issues or patches.
4. For a future full release, stage reviewed files from the final tested build in isolation. Reconcile dependencies and licenses, verify recovery and platform behavior, and obtain release approval before tagging.

The repository test checks staged paths, file modes and case collisions in a Git checkout. It skips the index check in source archives. Review file contents separately for sensitive information.

## Component limitations

- Studio includes the Clip recipe, local directory checks, snapshot storage and video output verification. The tests use temporary folders, simulated decoders and synthetic invalid credentials. No desktop launcher, rendering backend or provider credentials are included. Storyboard text is readable on disk. Use fictional prompts only.
- Mobile includes the synthetic credit ledger and preview shape. Transport and send functions are excluded. These checks cannot enforce billing on a live provider.
- Mesh estimates accept supplied MiB figures. They do not discover, reserve or authorize workers.
- Integration still requires current desktop and phone host sources, audit and task lifecycle dependencies, mesh membership and admission code, and hardware tests. Reconcile against one consistent source revision before connecting those components.
