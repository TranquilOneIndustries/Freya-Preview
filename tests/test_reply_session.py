"""Real ledger and bound files with synthetic desktop and excerpt views."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from freya.memory.deletion_ledger import DeletionLedger
from freya.memory.reply_session import ProtectedProfile, ReplySession, Stopped, Unavailable
from freya.tasks.writer import RootWriter
from test_partition_ledger import provision


class ReplySessionTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        db, ledger, _, self.item = provision(root, "profile")
        (root / "ledger").mkdir()
        self.db = db.rename(db.with_name("memory.db"))
        self.ledger = ledger.rename(root / "ledger" / "tombstones.db")
        writer = self.enterContext(closing(RootWriter(root / "session")))
        writer.claim(root / "session")
        self.binding = ProtectedProfile.capture(self.db.parent)
        self.desktop, self.excerpt = [], []
        self.session = ReplySession(self.binding, self.clear, self.clear_excerpt)
        self.question = None

    def clear(self):
        self.desktop.clear()
        self.excerpt.clear()

    def clear_excerpt(self, turn):
        if turn is self.question:
            self.excerpt.clear()

    def start(self, article=False):
        turn = self.session.begin()
        if article:
            self.question = turn
        with closing(sqlite3.connect(self.db)) as db, closing(DeletionLedger.open(self.ledger, db)) as log:
            turn.revision = log.store_id, log.check_source(db)
        return turn

    def delete(self):
        with closing(sqlite3.connect(self.db)) as db, closing(DeletionLedger.open(self.ledger, db)) as log:
            log.forget(db, [(self.item, "memory")])

    def display(self, turn):
        view = self.excerpt if turn is self.question else self.desktop
        return self.session.deliver(turn, "synthetic reply", view.append)

    def test_deletion_before_display_blocks_queued_reply(self):
        turn = self.start()
        self.delete()
        self.assertFalse(self.display(turn))
        self.assertFalse(self.session.finish(turn))
        self.assertFalse(self.desktop)
        with self.assertRaises(Unavailable):
            self.session.begin()

    def test_deletion_after_display_clears_earlier_excerpt_and_desktop(self):
        question = self.start(article=True)
        self.assertTrue(self.display(question))
        self.assertTrue(self.session.finish(question))
        turn = self.start()
        turn.commit()
        self.assertTrue(self.display(turn))
        self.delete()
        self.assertFalse(self.session.stop())
        self.assertFalse(self.session.finish(turn))
        self.assertTrue(self.session.protection_lost)
        self.assertFalse(self.desktop or self.excerpt)

    def test_stopped_excerpt_and_deletion_clear_both_views(self):
        self.desktop.append("previous")
        turn = self.start(article=True)
        self.assertTrue(self.display(turn))
        self.assertTrue(self.session.stop())
        self.delete()
        self.assertFalse(self.session.finish(turn))
        self.assertFalse(self.desktop or self.excerpt)

    def test_cancellation_clears_only_current_excerpt(self):
        self.desktop.append("previous")
        turn = self.start(article=True)
        self.assertTrue(self.display(turn))
        self.assertTrue(self.session.stop())
        with self.assertRaises(Stopped):
            turn.commit()
        self.assertTrue(self.session.finish(turn))
        self.assertFalse(self.excerpt)
        self.assertEqual(self.desktop, ["previous"])

    def test_stop_cannot_reverse_commit(self):
        turn = self.start()
        turn.commit()
        self.assertTrue(self.display(turn))
        self.assertFalse(self.session.stop())
        self.assertTrue(self.session.finish(turn))
        self.assertEqual(self.desktop, ["synthetic reply"])

    def test_close_before_finish_prevents_repaint(self):
        turn = self.start(article=True)
        self.assertTrue(self.display(turn))
        self.session.close()
        self.session.close()
        self.assertFalse(self.display(turn))
        self.assertFalse(self.excerpt)
        self.assertFalse(self.session.finish(turn))
        with self.assertRaises(Unavailable):
            self.session.begin()

    def test_old_callback_cannot_complete_new_turn(self):
        old = self.start()
        self.assertTrue(self.session.finish(old))
        live = self.start()
        self.assertFalse(self.session.finish(old))
        self.assertFalse(self.display(old))
        self.assertIs(self.session.turn, live)
        self.assertTrue(self.display(live))
        self.assertTrue(self.session.finish(live))

    def test_missing_revision_fails_closed(self):
        turn = self.session.begin()
        self.assertFalse(self.display(turn))
        self.assertTrue(self.session.protection_lost)

    def test_identical_ledger_replacement_refused(self):
        turn = self.start()
        self.assertTrue(self.display(turn))
        parked = self.ledger.rename(self.ledger.with_name("prior.db"))
        self.ledger.write_bytes(parked.read_bytes())
        self.assertFalse(self.session.finish(turn))
        self.assertTrue(self.session.protection_lost)
        self.assertFalse(self.desktop)

    def test_idle_poll_discards_previous_views_after_deletion(self):
        for article in (True, False):
            turn = self.start(article)
            self.assertTrue(self.display(turn))
            self.assertTrue(self.session.finish(turn))
        self.assertTrue(self.session.check_idle())
        self.delete()
        self.assertFalse(self.session.check_idle())
        self.assertFalse(self.desktop or self.excerpt)
        self.assertTrue(self.session.protection_lost)

    def test_next_request_cannot_overtake_deletion(self):
        turn = self.start(article=True)
        self.assertTrue(self.display(turn))
        self.assertTrue(self.session.finish(turn))
        self.delete()
        with self.assertRaises(Unavailable):
            self.session.begin()
        self.assertFalse(self.excerpt)
        self.assertIsNone(self.session.turn)

    def test_stale_startup_position_refused(self):
        turn = self.start()
        self.session.close()
        replacement = ReplySession(self.binding, self.clear, self.clear_excerpt,
                                   initial_revision=turn.revision)
        self.delete()
        with self.assertRaises(Unavailable):
            replacement.begin()
        self.assertTrue(replacement.protection_lost)

    def test_timer_cannot_interrupt_busy_or_closed_session(self):
        turn = self.start()
        self.assertFalse(self.session.check_idle())
        self.assertIs(self.session.turn, turn)
        self.session.close()
        self.assertFalse(self.session.check_idle())
        self.assertFalse(self.display(turn))
        self.assertFalse(self.session.finish(turn))

    def guarded(self):
        self.live = True
        self.session = ReplySession(self.binding, self.clear, self.clear_excerpt,
                                    session_live=lambda: self.live)

    def test_session_revoked_before_first_request(self):
        self.guarded()
        self.live = False
        with self.assertRaises(Unavailable):
            self.session.begin()
        self.assertIsNone(self.session.turn)

    def test_revoked_queued_reply_is_not_rendered(self):
        self.guarded()
        turn = self.start()
        self.live = False
        self.assertFalse(self.display(turn))
        self.assertFalse(self.desktop)
        self.assertTrue(turn.cancelled)
        self.assertFalse(self.session.finish(turn))
        self.live = True
        with self.assertRaises(Unavailable):
            self.session.begin()

    def test_idle_revocation_clears_reply_and_excerpt_without_deletion(self):
        self.guarded()
        for article in (True, False):
            turn = self.start(article)
            self.assertTrue(self.display(turn))
            self.assertTrue(self.session.finish(turn))
        self.live = False
        self.assertFalse(self.session.check_idle())
        self.assertFalse(self.excerpt or self.desktop)

    def test_revocation_after_commit_suppresses_display_without_undo(self):
        self.guarded()
        turn = self.start()
        turn.commit()
        self.live = False
        self.assertFalse(self.display(turn))
        self.assertTrue(turn.committed)
        self.assertFalse(turn.cancelled)
        self.assertFalse(self.session.finish(turn))

    def test_timer_rechecks_session_before_worker_supplies_position(self):
        self.guarded()
        turn = self.session.begin()
        self.assertFalse(self.session.check_idle())
        self.assertIs(self.session.turn, turn)
        self.live = False
        self.assertFalse(self.session.check_idle())
        self.assertTrue(turn.cancelled)
        self.assertTrue(self.session.protection_lost)

    def test_worker_checks_session_even_with_turn_permission(self):
        self.guarded()
        turn = self.start()
        turn.allowed = lambda: True
        turn.check()
        self.live = False
        with self.assertRaises(Stopped):
            turn.commit()
        self.assertFalse(turn.committed)
        self.assertFalse(self.session.finish(turn))

    def test_ambiguous_or_failed_session_lookup_clears_views(self):
        def broken():
            raise RuntimeError("offline")
        for probe in (broken, lambda: 1, lambda: None):
            with self.subTest(probe=probe):
                self.desktop.append("old reply")
                session = ReplySession(self.binding, self.clear, self.clear_excerpt,
                                       session_live=probe)
                self.assertFalse(session.check_idle())
                self.assertTrue(session.protection_lost)
                self.assertFalse(self.desktop)

    def test_revocation_during_ledger_read_prevents_render(self):
        from unittest.mock import patch
        self.guarded()
        turn = self.start()
        verify = ProtectedProfile.verify_delivery

        def withdraw(binding, profile, revision):
            verify(binding, profile, revision)
            self.live = False

        with patch.object(ProtectedProfile, "verify_delivery", withdraw):
            self.assertFalse(self.display(turn))
        self.assertFalse(self.desktop)

    def test_new_session_cannot_receive_an_old_callback(self):
        self.guarded()
        old = self.start()
        self.live = False
        self.assertFalse(self.display(old))
        self.guarded()
        current = self.start()
        self.assertFalse(self.display(old))
        self.assertTrue(self.display(current))
        self.assertTrue(self.session.finish(current))

    def test_worker_observed_revocation_cannot_be_undone_between_polls(self):
        from concurrent.futures import ThreadPoolExecutor
        self.guarded()
        turn = self.start()
        self.assertTrue(self.display(turn))
        self.live = False
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.assertRaises(Stopped):
                pool.submit(turn.check).result(timeout=5)
        self.live = True
        self.assertFalse(self.session.check_idle())
        self.assertFalse(self.desktop)
        self.assertTrue(self.session.protection_lost)

    def test_turn_denial_is_independent_of_session_lifetime(self):
        self.guarded()
        turn = self.start()
        turn.allowed = lambda: False
        with self.assertRaises(Stopped):
            turn.check()
        self.assertFalse(self.display(turn))
        self.assertTrue(self.session.finish(turn))
        self.assertTrue(self.session.check_idle())

    def test_session_withdrawn_during_turn_lookup_blocks_commit(self):
        self.guarded()
        turn = self.start()

        def allow_turn():
            self.live = False
            return True

        turn.allowed = allow_turn
        with self.assertRaises(Stopped):
            turn.commit()
        self.assertFalse(turn.committed)
        self.assertFalse(self.session.finish(turn))
