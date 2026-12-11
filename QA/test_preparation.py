import pathlib,importlib.util,unittest,copy
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'preparation.py'
spec=importlib.util.spec_from_file_location('preparation',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TestPreparation(unittest.TestCase):
 def setUp(self):
  self.a={'local_pass':True};self.c={'complete_within_scope':True,'degenerate_skipped':0,'contact_pairs':0,'classified_counts':dict.fromkeys(['same_shell_transverse','between_shells_transverse','same_shell_other','between_shells_other'],0)}
 def test_clean(self):self.assertTrue(m.preflight(self.a,self.c)['accepted'])
 def test_audit_failed(self):self.a['local_pass']=False;self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def test_missing_audit(self):self.assertFalse(m.preflight({},self.c)['accepted'])
 def test_incomplete(self):self.c['complete_within_scope']=False;self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def test_degenerate(self):self.c['degenerate_skipped']=1;self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def contact(self,k):self.c['classified_counts'][k]=1;self.c['contact_pairs']=1;return m.preflight(self.a,self.c)
 def test_same_cross(self):self.assertFalse(self.contact('same_shell_transverse')['accepted'])
 def test_between_cross(self):self.assertFalse(self.contact('between_shells_transverse')['accepted'])
 def test_other_warns(self):r=self.contact('between_shells_other');self.assertTrue(r['accepted']);self.assertTrue(r['warnings'])
 def test_missing_count(self):del self.c['classified_counts']['same_shell_other'];self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def test_inconsistent(self):self.c['contact_pairs']=2;self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def test_negative_count(self):self.c['classified_counts']['same_shell_other']=-1;self.assertFalse(m.preflight(self.a,self.c)['accepted'])
 def test_valid_weights(self):self.assertEqual(m.validate_weights([{'A':.4,'B':.6},{'A':1}],{'A','B'})['max_influences'],2)
 def test_bad_sum(self):
  with self.assertRaises(ValueError):m.validate_weights([{'A':.5}],{'A'})
 def test_unknown_bone(self):
  with self.assertRaises(ValueError):m.validate_weights([{'Root':1}],{'A'})
 def test_empty_vertex(self):
  with self.assertRaises(ValueError):m.validate_weights([{}],{'A'})
 def test_nan(self):
  with self.assertRaises(ValueError):m.validate_weights([{'A':float('nan')}],{'A'})
 def test_five_bones(self):
  with self.assertRaises(ValueError):m.validate_weights([dict.fromkeys('ABCDE',.2)],set('ABCDE'))
 def test_negative(self):
  with self.assertRaises(ValueError):m.validate_weights([{'A':-.1,'B':1.1}],{'A','B'})
 def test_success(self):
  r={};calls=[];self.assertTrue(m.run_stages([('a',lambda:calls.append('a')),('b',lambda:calls.append('b'))],lambda:calls.append('rollback'),r));self.assertEqual(calls,['a','b']);self.assertEqual(r['status'],'CANDIDATE_REVIEW');self.assertFalse(r['official_validation'])
 def test_rollback(self):
  r={};calls=[]
  def fail():raise ValueError('test')
  self.assertFalse(m.run_stages([('a',lambda:calls.append('a')),('bad',fail),('b',lambda:calls.append('b'))],lambda:calls.append('rollback'),r));self.assertEqual(calls,['a','rollback']);self.assertEqual(r['stages'][-1]['status'],'FAILED');self.assertEqual(r['rollback'],'COMPLETE')
 def test_rollback_failure(self):
  r={}
  def fail():raise RuntimeError('error')
  self.assertFalse(m.run_stages([('a',fail)],fail,r));self.assertEqual(r['rollback'],'FAILED')
if __name__=='__main__':unittest.main(verbosity=2)
