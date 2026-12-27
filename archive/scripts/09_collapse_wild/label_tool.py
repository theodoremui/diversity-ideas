"""A small local labelling tool for proposal 09's hand labels (plan Section 5.4, item 1).

It serves one label set at a time on this computer only (http://127.0.0.1:8765), shows one item at a time
with its context, and appends each label to a CSV file next to the item file, so labelling can stop and
resume at any point. Nothing is sent anywhere: the server binds to the loopback address, loads no outside
scripts or fonts, and reads and writes only files under data/derived/.

An item file is JSON written by draw_labels.py:

    {"set": "novelty_dev", "instructions": "...", "labels": [{"key": "1", "value": "stated", "text": "..."}, ...],
     "items": [{"id": "N0001", "target": "...", "context": ["...", ...], "note": "..."}, ...]}

Items are shown in the file's order (already random) with only their ID; the labeller sees no score and no
date. Keys: the number keys pick a label, U undoes the last label, N adds a note to the next label.

Usage, from the repository root:
    uv run --frozen python scripts/09_collapse_wild/label_tool.py data/derived/09_collapse_wild/labels/novelty_dev_items.json
"""
import csv
import html
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HOST, PORT = '127.0.0.1', 8765

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Labels: {set}</title>
<style>
body{{font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222;background:#fafafa}}
.target{{background:#fff;border:2px solid #345;padding:12px 14px;border-radius:6px;font-size:18px}}
.ctx li{{margin:6px 0;background:#fff;border:1px solid #ddd;padding:6px 10px;border-radius:4px;list-style:none}}
.ctx{{padding:0}} .labels button{{margin:4px 6px 4px 0;padding:8px 12px;font-size:15px}}
.meta{{color:#666;font-size:13px}} details{{margin:12px 0}} textarea{{width:100%;height:40px}}
</style></head><body>
<div class="meta" id="progress"></div>
<details><summary>Instructions</summary><div>{instructions}</div></details>
<p class="meta">Item <b id="iid"></b> <span id="inote"></span></p>
<div class="target" id="target"></div>
<h4>Shown for comparison</h4><ul class="ctx" id="ctx"></ul>
<div class="labels" id="labels"></div>
<p><textarea id="note" placeholder="Optional note for this item (press N to focus)"></textarea></p>
<p class="meta">Keys: {keys}; U undoes the last label.</p>
<script>
const LABELS = {labels};
let cur = null;
function esc(t){{const d=document.createElement('div');d.textContent=t;return d.innerHTML;}}
async function load(){{
  const r = await fetch('/next'); const j = await r.json();
  document.getElementById('progress').textContent = j.done + ' of ' + j.total + ' labelled';
  if(!j.item){{document.getElementById('target').textContent='All items are labelled. You can close this page.';
    document.getElementById('ctx').innerHTML=''; cur=null; return;}}
  cur = j.item;
  document.getElementById('iid').textContent = cur.id;
  document.getElementById('inote').textContent = cur.note || '';
  document.getElementById('target').innerHTML = esc(cur.target);
  document.getElementById('ctx').innerHTML = (cur.context||[]).map(c=>'<li>'+esc(c)+'</li>').join('') || '<li>(nothing found)</li>';
  document.getElementById('note').value='';
}}
async function send(value){{
  if(!cur) return;
  await fetch('/label',{{method:'POST',body:JSON.stringify({{id:cur.id,label:value,note:document.getElementById('note').value}})}});
  load();
}}
async function undo(){{await fetch('/undo',{{method:'POST'}}); load();}}
document.getElementById('labels').innerHTML = LABELS.map(l=>'<button onclick="send(\\''+l.value+'\\')">'+l.key+'. '+esc(l.text)+'</button>').join('');
document.addEventListener('keydown',e=>{{
  if(document.activeElement.id==='note'){{ if(e.key==='Escape') document.activeElement.blur(); return; }}
  const l = LABELS.find(x=>x.key===e.key); if(l){{send(l.value); return;}}
  if(e.key==='u'||e.key==='U') undo();
  if(e.key==='n'||e.key==='N'){{e.preventDefault(); document.getElementById('note').focus();}}
}});
load();
</script></body></html>"""


class LabelSet:
    """The items of one label set and the CSV of labels given so far."""

    def __init__(self, path):
        self.path = Path(path)
        self.spec = json.loads(self.path.read_text())
        self.out = self.path.with_name(self.path.stem.replace('_items', '') + '_labels.csv')
        self.values = {l['value'] for l in self.spec['labels']}

    def labelled(self):
        if not self.out.exists():
            return {}
        with open(self.out) as f:
            return {r['id']: r for r in csv.DictReader(f)}

    def next_item(self):
        done = self.labelled()
        for it in self.spec['items']:
            if it['id'] not in done:
                return it, len(done)
        return None, len(done)

    def add(self, item_id, label, note):
        assert label in self.values, 'unknown label'
        new = not self.out.exists()
        with open(self.out, 'a', newline='') as f:
            w = csv.writer(f)
            if new:
                w.writerow(['id', 'label', 'note', 'time'])
            w.writerow([item_id, label, note.replace('\n', ' '), time.strftime('%Y-%m-%d %H:%M:%S')])

    def undo(self):
        if not self.out.exists():
            return
        lines = self.out.read_text().splitlines()
        if len(lines) > 1:
            self.out.write_text('\n'.join(lines[:-1]) + '\n')


def handler(ls):
    page = PAGE.format(set=html.escape(ls.spec['set']), instructions=ls.spec.get('instructions', ''),
                       labels=json.dumps(ls.spec['labels']),
                       keys=', '.join(f"{l['key']} = {html.escape(l['text'])}" for l in ls.spec['labels']))

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, ctype='application/json'):
            data = body.encode('utf8')
            self.send_response(200)
            self.send_header('Content-Type', ctype + '; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == '/':
                self._send(page, 'text/html')
            elif self.path == '/next':
                it, done = ls.next_item()
                self._send(json.dumps(dict(item=it, done=done, total=len(ls.spec['items']))))
            else:
                self.send_error(404)

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)) or 0)
            if self.path == '/label':
                r = json.loads(body)
                ls.add(r['id'], r['label'], r.get('note', ''))
                self._send('{}')
            elif self.path == '/undo':
                ls.undo()
                self._send('{}')
            else:
                self.send_error(404)
    return H


if __name__ == '__main__':
    ls = LabelSet(sys.argv[1])
    print(f"Labelling {ls.spec['set']}: open http://{HOST}:{PORT} in a browser. Labels go to {ls.out}. Ctrl-C stops.")
    HTTPServer((HOST, PORT), handler(ls)).serve_forever()
