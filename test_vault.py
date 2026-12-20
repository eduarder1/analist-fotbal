from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from vault import transaction, restore, inventory


class VaultTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/"2627.json"
        self.path.write_text('{"A vs B":{"pick":"1","prob":[0.5,0.3,0.2]}}')
        self.original=inventory(self.root)

    def test_restore(self):
        with transaction(self.root) as stage:
            (stage/"raport.md").write_text("ok")
        dest=self.root/"recovered"
        archive=next((self.root/"backups").glob("*.zip"))
        restore(archive,dest)
        self.assertEqual(self.original,inventory(dest))
        with self.assertRaises(FileExistsError):
            restore(archive,dest)

    def test_guard(self):
        with self.assertRaises(ValueError):
            with transaction(self.root) as stage:
                (stage/self.path.name).write_text("{}")
        self.assertEqual(self.original,inventory(self.root))

    def test_lock(self):
        with transaction(self.root):
            with self.assertRaises(FileExistsError):
                with transaction(self.root):
                    self.fail("Concurrent update")

    def test_partial_write(self):
        real=Path.replace
        counter=[]
        def fail_second(p,target):
            counter.append(p)
            if len(counter)==2:
                raise OSError("test failure")
            return real(p,target)
        with patch.object(Path,"replace",fail_second),self.assertRaises(OSError):
            with transaction(self.root) as stage:
                (stage/"raport.md").write_text("new report")
                (stage/"profiles.json").write_text("{}")
        self.assertEqual(self.original,inventory(self.root))

if __name__=="__main__":
    unittest.main()
