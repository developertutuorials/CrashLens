import unittest,io,tempfile
from engine import *
def report(id='r1',user='u1',line=10,method='save',crashed='yes'):
    return f'=== report {id} ===\ntime: 2026-01-01T00:00:00Z\nrelease: 1.0\nuser: {user}\ndevice: Phone\ncrashed: {crashed}\n\njava.lang.NullPointerException: missing value\n at example.app.Editor.{method}(Editor.kt:{line})\n'
class Tests(unittest.TestCase):
    def setUp(self): self.db=connect(':memory:')
    def tearDown(self): self.db.close()
    def add(self,s): return ingest(self.db,io.StringIO(s),'week.txt')
    def test_validation(self):
        self.assertIsNone(parse(report().replace('device: Phone\n',''))); self.assertIsNotNone(parse(report().replace('user: u1\n','')))
    def test_duplicate(self):
        self.assertEqual(self.add(report()+report()),dict(added=1,duplicates=1,invalid=0)); self.assertEqual(self.add(report())['duplicates'],1)
    def test_lifecycle(self):
        self.add(report()); first=issues(self.db)[0]; self.assertEqual(first['status'],'new'); self.add(report('r2',line=20)); self.assertEqual(issues(self.db)[0]['status'],'ongoing'); self.add(''); self.assertEqual(issues(self.db)[0]['status'],'quiet'); self.add(report('r3')); last=issues(self.db)[0]; self.assertEqual((last['id'],last['status'],last['reports'],last['users']),(first['id'],'back',3,1))
    def test_distinct(self):
        self.add(report()+report('r2',method='load')); self.assertEqual(len(issues(self.db)),2)
    def test_wrapped(self):
        self.add(report()); self.add(report('r2').replace('java.lang.NullPointerException','java.lang.RuntimeException: failed\nCaused by: java.lang.NullPointerException')); self.assertEqual(len(issues(self.db)),1)
    def test_reset(self):
        self.add(report()); reset(self.db); self.assertEqual(issues(self.db),[]); self.assertEqual(self.add(report())['added'],1)
    def test_unknown_user(self):
        self.add(report(user='')); self.assertEqual(issues(self.db)[0]['users'],0)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=d+'/db'; db=connect(p); ingest(db,io.StringIO(report()),'one'); old=issues(db)[0]['id']; db.close(); db=connect(p); ingest(db,io.StringIO(report('r2',line=50)),'two'); self.assertEqual(issues(db)[0]['id'],old); db.close()
if __name__=='__main__': unittest.main()
