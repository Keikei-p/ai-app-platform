"""Offline ToDo display order: execute generated render/remove functions in Node."""
import json
import shutil
import subprocess
import unittest
from src.core.generator import StarterGenerator

HARNESS = r'''
const assert=require('node:assert/strict');
const appType=process.argv[1],hasDatabase=process.argv[2]==='true';
const list={children:[],set innerHTML(v){this.children=[];},append(v){this.children.push(v);}};
const emptyState={},statPrimary={};
const document={createElement:()=>({children:[],setAttribute(){},append(...v){this.children.push(...v);}})};
const initial=[{title:'old'},{title:'middle'},{title:'new'}];
let localRows=initial.slice(),saved=null,approved=true;
const localStorage={setItem(k,v){assert.equal(k,'rows');saved=JSON.parse(v);}};
const setStatus=()=>{},confirmAction=async()=>approved;
const titles=()=>list.children.map(li=>li.children[0].textContent);
const mapped=()=>localRows.map((row,id)=>({...row,id}));
'''
EXERCISE = r'''
(async()=>{
  render(mapped());
  const before=titles();
  const original=localRows.map(r=>r.title);
  approved=false;
  await list.children[0].children[1].onclick();
  const cancelled=titles();
  approved=true;
  if(!hasDatabase)await list.children[0].children[1].onclick();
  console.log(JSON.stringify({before,original,cancelled,after:titles(),saved,count:statPrimary.textContent}));
})().catch(e=>{console.error(e);process.exitCode=1;});
'''


class TodoOrderTests(unittest.TestCase):
    def exercise(self, kind='todo', database=False):
        node = shutil.which('node')
        self.assertIsNotNone(node, 'Node.js is required for behavior verification')
        js = StarterGenerator()._script_for_type(kind, False, database)
        fragment = js[js.index('function render(rows)'):js.index('async function api(')]
        result = subprocess.run([node, '-e', HARNESS + fragment + EXERCISE,
                                 kind, str(database).lower()], capture_output=True,
                                text=True, timeout=20, check=True)
        return json.loads(result.stdout)

    def test_newest_first(self):
        self.assertEqual(self.exercise()['before'], ['new','middle','old'])

    def test_delete_visible_newest_preserves_correct_ids(self):
        r = self.exercise()
        self.assertEqual(r['saved'], [{'title':'old'},{'title':'middle'}])
        self.assertEqual(r['after'], ['middle','old'])
        self.assertEqual(r['count'], '2')

    def test_cancel_and_render_do_not_mutate_storage_order(self):
        r = self.exercise()
        self.assertEqual(r['original'], ['old','middle','new'])
        self.assertEqual(r['cancelled'], r['before'])

    def test_inventory_order_unchanged(self):
        self.assertEqual(self.exercise('inventory')['before'], ['old','middle','new'])

    def test_database_order_unchanged(self):
        self.assertEqual(self.exercise(database=True)['before'], ['old','middle','new'])
