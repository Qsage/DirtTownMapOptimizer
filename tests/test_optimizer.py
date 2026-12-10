import unittest,tempfile,tomllib
from pathlib import Path
from optimizer import optimize,run

def row(x,material='sand',extra='',z=2):
    return f'  {{ tool = "paint", material = "{material}", x = {x}, z = {z}, radius = 3, thickness = 1{extra}, points = [[{x}, {z}, 0]] }},\n'
def doc(rows): return 'name = "old"\nrecipe = [\n'+rows+']\n[site]\ncells = 512\n'
class Tests(unittest.TestCase):
    def test_batch(self):
        t,s=optimize(doc(''.join(row(i) for i in range(10))),4); self.assertEqual((s.old_paint,s.new_paint,s.points),(10,3,10)); self.assertEqual([len(x['points']) for x in tomllib.loads(t)['recipe']],[4,4,2])
    def test_material_order(self):
        t,s=optimize(doc(row(1)+row(2,'rock')+row(3))); self.assertEqual(s.new_paint,3)
    def test_mission_barrier(self):
        task='  { tool = "task_add", id = "task:2", kind = "fill", tonnes = 55 },\n'; t,s=optimize(doc(row(1)+task+row(2))); self.assertIn(task,t); self.assertEqual(s.new_paint,2)
    def test_parameters(self):
        t,s=optimize(doc(row(1)+row(2,extra=', taper = false')+row(3,extra=', taper = false'))); self.assertEqual(s.new_paint,2)
    def test_unknown(self):
        d=doc(row(1,extra=', unknown = 1')+row(2,extra=', unknown = 1')); self.assertEqual(optimize(d)[0],d)
    def test_comment(self):
        d=doc(row(1)+'  # do not move\n'+row(2)); self.assertEqual(optimize(d)[0],d)
    def test_rename(self):
        t,s=optimize(doc(row(1)),rename='new_map'); self.assertEqual(tomllib.loads(t)['name'],'new_map')
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.toml'; p.write_text(doc(row(1))); q=Path(d)/'b.toml'; q.write_text('original');
            with self.assertRaises(FileExistsError): run(p,q)
            self.assertEqual(q.read_text(),'original')
    def test_existing_batch(self):
        d=doc(row(1)+row(2)); a,_=optimize(d); b,_=optimize(a); self.assertEqual(a,b)
    def test_nonzero_third(self):
        d=doc(row(1).replace(', 2, 0]]',', 2, 1]]')+row(2)); self.assertEqual(optimize(d)[0],d)

class SculptTests(unittest.TestCase):
    def stroke(self,tool='raise',x=1, strength=.1, extra=''):
        field='weight' if tool in ('smooth','flatten','terrace') else 'thickness'
        return f'  {{ tool = "{tool}", x = {x}, z = 2, radius = 6, hardness = 0.5, {field} = {strength}{extra}, points = [[{x}, 2, {strength}], [{x}, 3, 0.02]] }},\n'
    def test_exact(self):
        t,s=optimize(doc(self.stroke()+self.stroke(x=2))); self.assertEqual((s.old_sculpt,s.new_sculpt,s.sculpt_points),(2,1,4))
    def test_different_strength(self):
        d=doc(self.stroke()+self.stroke(x=2,strength=.2)); self.assertEqual(optimize(d)[0],d); t,s=optimize(d,experimental=True); self.assertEqual(s.new_sculpt,1); self.assertEqual(tomllib.loads(t)['recipe'][0]['points'][2][2],.2)
    def test_height_barrier(self):
        d=doc(self.stroke('flatten',extra=', height = 2')+self.stroke('flatten',x=2,extra=', height = 3')); self.assertEqual(optimize(d,experimental=True)[0],d)
    def test_tool_barrier(self):
        d=doc(self.stroke()+self.stroke('lower')+self.stroke()); self.assertEqual(optimize(d,experimental=True)[0],d)
    def test_disabled(self):
        d=doc(self.stroke()+self.stroke(x=2)); self.assertEqual(optimize(d,sculpt=False)[0],d)
    def test_unknown(self):
        d=doc(self.stroke(extra=', mystery = 1')+self.stroke(x=2,extra=', mystery = 1')); self.assertEqual(optimize(d,experimental=True)[0],d)
    def test_strength_mismatch(self):
        d=doc(self.stroke().replace('thickness = 0.1','thickness = 0.2')+self.stroke()); self.assertEqual(optimize(d,experimental=True)[0],d)
    def test_spread(self):
        a=self.stroke('spread').replace(', 2, 0.1]',', 2, 0]').replace(', 3, 0.02]',', 3, 0]'); t,s=optimize(doc(a+a)); self.assertEqual(s.new_sculpt,1)
if __name__=='__main__': unittest.main()
