import tempfile
import unittest
from pathlib import Path
from clinic import PayerStore
from relay import Inbox
class DurableRecovery(unittest.TestCase):
    def test_reopen_after_ambiguous_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            clinic=Inbox(path/'clinic.db')
            payer=PayerStore(path/'payer.db')
            clinic.submit('sample',payer,timeout=True)
            clinic.db.close()
            payer.db.close()
            clinic=Inbox(path/'clinic.db')
            payer=PayerStore(path/'payer.db')
            try:
                clinic.receive(payer.inquiry('sample'))
                payer.update('sample','needs-document')
                clinic.receive(payer.inquiry('sample'))
                self.assertEqual(clinic.queue()[0]['state'],'needs-document')
                clinic.submit('sample',payer,document='signed-referral')
                self.assertEqual(clinic.queue()[0]['state'],'approved')
            finally:
                clinic.db.close()
                payer.db.close()

