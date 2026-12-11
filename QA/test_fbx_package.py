import importlib.util, pathlib, tempfile, unittest, struct, json, hashlib
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'fbx_package.py'
spec=importlib.util.spec_from_file_location('fbx_package',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TestFBX(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.dest=self.root/'QA'
 def tearDown(self):self.tmp.cleanup()
 def valid(self,path,opts):pathlib.Path(path).write_bytes(m.MAGIC+struct.pack('<I',7400)+b'0'*100)
 def test_options(self):
  o=m.options();self.assertTrue(o['use_selection']);self.assertTrue(o['embed_textures']);self.assertEqual(o['apply_scale_options'],'FBX_SCALE_UNITS');self.assertFalse(o['add_leaf_bones']);self.assertFalse(o['bake_anim']);self.assertFalse(o['use_mesh_modifiers']);self.assertEqual(o['object_types'],{'ARMATURE','MESH','EMPTY'})
 def test_names(self):self.assertEqual(m.candidate_names('Test'),['Test_InnerCage','Test_OuterCage'])
 def test_empty_name(self):
  with self.assertRaises(ValueError):m.candidate_names('')
 def test_utf8_long_name(self):
  with self.assertRaises(ValueError):m.candidate_names('é'*30)
 def test_manifest(self):
  r=m.package(self.dest,self.valid,{'pose_validated':False,'official_validation':True});self.assertFalse(r['official_validation']);self.assertFalse(r['native_roundtrip_verified']);self.assertEqual(r['status'],'EXPORTED_CANDIDATE');self.assertEqual(json.loads((self.dest/'ZK_Exportacion.json').read_text()),r)
 def test_hash(self):
  r=m.package(self.dest,self.valid,{});p=self.dest/'Accessory.fbx';self.assertEqual(r['file_info']['sha256'],hashlib.sha256(p.read_bytes()).hexdigest());self.assertEqual(r['file_info']['bytes'],p.stat().st_size)
 def test_version(self):self.assertEqual(m.package(self.dest,self.valid,{})['file_info']['fbx_version'],7400)
 def test_existing_preserved(self):
  self.dest.mkdir();p=self.dest/'original';p.write_text('keep')
  with self.assertRaises(FileExistsError):m.package(self.dest,self.valid,{})
  self.assertEqual(p.read_text(),'keep')
 def test_bad_name(self):
  with self.assertRaises(ValueError):m.package(self.root/'invalid name',self.valid,{})
 def test_writer_failure(self):
  def fail(p,o):pathlib.Path(p).write_bytes(b'partial');raise RuntimeError('test')
  with self.assertRaises(RuntimeError):m.package(self.dest,fail,{})
  self.assertFalse(self.dest.exists())
 def test_no_file(self):
  with self.assertRaises(FileNotFoundError):m.package(self.dest,lambda p,o:None,{})
  self.assertFalse(self.dest.exists())
 def test_invalid_magic(self):
  with self.assertRaises(ValueError):m.package(self.dest,lambda p,o:pathlib.Path(p).write_bytes(b'a'*100),{})
  self.assertFalse(self.dest.exists())
 def test_truncated(self):
  with self.assertRaises(ValueError):m.package(self.dest,lambda p,o:pathlib.Path(p).write_bytes(m.MAGIC+struct.pack('<I',7400)),{})
  self.assertFalse(self.dest.exists())
 def test_bad_version(self):
  with self.assertRaises(ValueError):m.package(self.dest,lambda p,o:pathlib.Path(p).write_bytes(m.MAGIC+struct.pack('<I',123)+b'x'*100),{})
 def test_report_failure(self):
  with self.assertRaises(ValueError):m.package(self.dest,self.valid,{'x':float('nan')})
  self.assertFalse(self.dest.exists())
if __name__=='__main__':unittest.main(verbosity=2)
