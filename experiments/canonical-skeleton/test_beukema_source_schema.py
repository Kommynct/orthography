import hashlib
import struct
import unittest
import zlib

import beukema_source_schema as b

def chunk(kind,payload):
    return struct.pack(">I",len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload))

class SchemaTests(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(b.manifest()),13)
    def test_training_schema_no_values(self):
        r=b.header(b"block,response,rt,type,keyPressed,correctKey\n\xff\xfe,PRIVATE\n",",")
        self.assertTrue(r["explicit_selected_key"])
        self.assertTrue(r["target_or_trial_type"])
        self.assertEqual(r["physical_records"],2)
        self.assertEqual(r["data_rows_interpreted"],0)
        self.assertNotIn("PRIVATE",str(r))
    def test_event_schema_not_choice(self):
        r=b.header(b"onset\tduration\ttrial_type\tprivate-name\n\xff\n","\t")
        self.assertFalse(r["explicit_selected_key"])
        self.assertTrue(r["target_or_trial_type"])
        self.assertIsNone(r["masked_header"][-1])
    def test_generic_response_not_explicit(self):
        self.assertFalse(b.header(b"response,correct\n"," ,".strip())["explicit_selected_key"])
    def test_pointer(self):
        digest="a"*64
        key=f"SHA256E-s100--{digest}.png"
        self.assertEqual(b.pointer(f"../../.git/annex/objects/{key}/{key}".encode())["annex_sha256"],digest)
        with self.assertRaises(ValueError):
            b.pointer(b"invalid")
    def test_png_crc(self):
        raw=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\0"))+chunk(b"IEND",b"")
        self.assertEqual(b.png_geometry(raw)["width"],1)
        bad=bytearray(raw);bad[-1]^=1
        with self.assertRaises(ValueError):
            b.png_geometry(bytes(bad))
    def test_blob_guard(self):
        raw=b"onset\tduration\ttrial_type\n"
        m={"size":len(raw),"blob":"0"*40,"path":"x","role":"event_header"}
        with self.assertRaises(ValueError):
            b.inspect(m,raw)
