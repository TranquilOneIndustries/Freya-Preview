# Freya

Freya is a local-first AI assistant. This public engineering preview lets you test how it handles memory, permissions and interrupted work using Python and SQLite. It runs offline without a model, account, GPU or microphone.

**Help wanted** · [Pick a review task](#where-help-would-make-a-difference) · [Report a reproducible issue](REVIEW.md#contributing-a-finding) · [Review guide](REVIEW.md)

This repository includes selected offline components. The Windows application, device pairing host, personal profiles and model weights are outside this checkout.

## Try it locally

Use Python 3.12 with SQLite FTS5. The tests use the standard library. Some tests start short-lived child processes. Copy the HTTPS URL from the repository's **Code** menu and replace `REPOSITORY_URL` in the first command. Use a fresh working directory.

```sh
git clone --single-branch REPOSITORY_URL freya-preview
cd freya-preview
python -B -m freya
python -B -m unittest discover -s tests
```

If needed, substitute `python3.12` or `py -3.12` for `python`. The example opens a temporary catalog, checks a quotation against its source, revokes access and removes the catalog on exit.

```text
Before permission: denied
Workshop lesson [00:12–00:15]  Check the bearing width twice.
After revocation: denied
Audit verified: 4 events
```

The four events are two denials, one dispatch and one outcome. The audit checks consistency within this run. It does not establish independent custody.

## Where help would make a difference

Each task below can be tackled in this checkout with invented data. A small reproducible test is useful on its own.

| Pick a task | Start here | Useful result |
| --- | --- | --- |
| Check a reply that arrives late | [Reply session tests](tests/test_reply_session.py) | Queue two callbacks, withdraw access and reopen a session. Show whether any old text reaches the new view. Include the callback order. |
| Interrupt a save and reopen twice | [Process-loss tests](tests/test_origin_process_loss.py) | Add a deterministic interruption at a new boundary. Check which version is readable after each restart and whether any effect repeats. |
| Review worker accounting | [Handback tests](tests/test_handback_accounting.py) | Supply delayed or conflicting exit and outcome observations. Confirm that an unknown outcome stays held and cannot trigger a retry. |
| Check platform behavior | [Review guide](REVIEW.md) | Run the suite on a second OS. Report Python and SQLite versions, the first failure and all skips, using a clean checkout. |

Please include the branch and commit with your report. Use synthetic examples only. Leave out real transcripts, recordings, credentials, local paths and private logs.

## Session controls

The [reply session](freya/memory/reply_session.py) now accepts a live session check. A client can use it to stop a pending reply when access changes and clear a previously displayed excerpt on the next UI check. A withdrawal seen by the worker still counts if the UI misses it between polls. An already committed operation stays committed, but its result can be withheld.

The [verification guide](REVIEW.md#verification) describes the synthetic clients, temporary stores and test commands. Real devices and live providers require separate validation.

## Explore the code

| Start here | What to look for |
| --- | --- |
| [Demo](freya/__main__.py) | Follow one request through a temporary grant and revocation. |
| [Core](freya/core) | Capability registry, policy, audit events and streamed output handling. |
| [Media](freya/media) | Verify timestamps and verbatim evidence against a source revision. |
| [Studio](freya/image) | Save offline scene recipes and verify video output using simulated decoders in tests. |
| [Mobile](freya/mobile) | Rehearse reservations against a synthetic budget without a network transport. |
| [Memory](freya/memory) | Review deletion records, interrupted writes and partition outcomes. |
| [Tasks](freya/tasks) | Track worker reservations, receipts and Linux process handback. |
| [Storage](freya/storage) | Read bounded pages and review release evidence. |
| [Academy](freya/academy) and [engineering](freya/engineering) | Compare synthetic candidates and review changes without live training. |
| [Tests](tests) | Inspect synthetic data, cancellation, recovery and negative cases. |

## Scope and status

The example runs independently of any personal configuration. The recovery and release protocols are experimental. This repository does not include a complete application distribution.

No open-source license has been selected. Contact the project maintainers before reuse or redistribution.
