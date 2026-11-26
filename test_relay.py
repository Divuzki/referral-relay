import unittest
from relay import CallbackPayer,PollingPayer,scenario
class AdapterContract(unittest.TestCase):
    def test_transports(self):
        for adapter in [PollingPayer,CallbackPayer]:
            with self.subTest(adapter=adapter):
                data=scenario(adapter())
                self.assertEqual(len(data['completed']),1)
                self.assertEqual(data['waiting'][0]['next_action'],'Upload signed referral form')
                self.assertEqual(data['completed'][0]['state'],'approved')
                self.assertEqual([e['kind'] for e in data['history']],['submit','timeout','response','duplicate','response','submit','response'])

