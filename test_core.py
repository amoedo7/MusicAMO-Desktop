import tempfile, unittest
from pathlib import Path
import core
class Tests(unittest.TestCase):
    def test_links(self):
        links,bad=core.parse_links("https://youtu.be/abcdefghijk\nhttps://www.youtube.com/watch?v=abcdefghijk&list=PL12\nhttps://example.com/x\n# comentario\nhttps://www.youtube.com/playlist?list=PL123")
        self.assertEqual(len(links),2)
        self.assertEqual(len(bad),1)
    def test_archive(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            f=p/"Tema [abcdefghijk].mp3"
            f.write_bytes(b"test")
            a,ids=core.archive_from_disk(p)
            self.assertEqual(ids,{"abcdefghijk"})
            self.assertEqual(a.read_text(),"youtube abcdefghijk\n")
            f.unlink()
            self.assertFalse(core.archive_from_disk(p)[1])
    def test_invalid(self):
        for url in ["https://youtube.com.evil.test/watch?v=abcdefghijk","file:///x","--exec","https://youtube.com/watch?v=abc"]:
            with self.assertRaises(ValueError): core.normalize(url)
if __name__=="__main__": unittest.main()
