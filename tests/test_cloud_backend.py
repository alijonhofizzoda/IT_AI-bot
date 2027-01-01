import os
import unittest
from unittest.mock import patch
from services.cloud_backend import cloud_enabled, cloud_address, mentor_payload


class CloudBackendTests(unittest.TestCase):
    def test_local_is_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(cloud_enabled())

    def test_must_use_https_origin(self):
        with patch.dict(os.environ, {'ITAI_MENTOR_SERVER':'http://example.test'}):
            with self.assertRaises(ValueError):
                cloud_address()

    def test_payload_has_no_old_dialogue_or_id(self):
        data = {'messages': [{'role':'system','content':'Teacher mode'},
                             {'role':'user','content':'private previous'},
                             {'role':'assistant','content':'previous answer'},
                             {'role':'user','content':'2+3?'}], 'telegram_id':123}
        self.assertEqual(mentor_payload(data), {'prompt':'Teacher mode','text':'2+3?'})

    def test_size(self):
        with self.assertRaises(ValueError):
            mentor_payload({'messages':[{'content':'Teacher'}, {'content':'x'*8001}]})
