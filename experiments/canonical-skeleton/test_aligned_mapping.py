import unittest
from aligned_mapping import key,join
class Mapping(unittest.TestCase):
    def test_author_token(self):
        self.assertEqual(key("0001_exp_dnn_0_elephant_elephant8.png"),"elephant8")
        self.assertEqual(key("0001_ske_0_cat_00_cat-0009-sketch-16.png"),"cat-0009-sketch-16")
    def test_bijection(self):
        a=[{"name":"cat1.png","category":"cat","sha256":"a"},{"name":"dog2.png","category":"dog","sha256":"b"}]
        r=[("1","1","001_x_cat1.png","cat","0"),("1","2","002_x_dog2.png","dog","0")]
        self.assertTrue(join("edge",r,a)["complete_bijection"])
        self.assertFalse(join("edge",[r[0],r[0]],a)["complete_bijection"])
    def test_collision(self):
        with self.assertRaises(ValueError):join("edge",[],[{"name":"cat1.png"},{"name":"001_cat1.png"}])

    def test_root_wheel_metadata(self):
        import io,zipfile
        from aligned_wheel_lock import metadata
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("torch-2.8.0+cpu.dist-info/METADATA","Name: torch\nVersion: 2.8.0+cpu\n")
            z.writestr("torch/vendor/demo-1.dist-info/METADATA","Name: demo\nVersion: 1\n")
        with zipfile.ZipFile(b) as z:
            self.assertEqual(metadata(z)["Name"],"torch")
