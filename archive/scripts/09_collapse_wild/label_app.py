"""One local page for hand labels: label new items and go back to change earlier ones (proposal 09).

This replaces running label_tool.py and a separate review page side by side. Two pages that both act on
number keys let keystrokes reach the wrong page (for example Cmd+1 and Cmd+2, the browser's shortcuts
for switching tabs, read as labels 1 and 2), and a held or double-pressed key could send a label twice.
This page guards against each of those:

* keys pressed with Cmd, Ctrl or Alt, and repeats from a held key, are ignored;
* while a label is being saved, further keys and clicks are ignored;
* the server accepts a new label only for an item that has no label yet, and a change only for an item
  that has one, so a stale tab cannot add or alter an item it is not showing;
* a change that repeats the item's current label and note is not written.

Storage is the same as label_tool.py, which is part of the first freeze and is not changed: the labels
CSV next to the item file, one row per label, and the newest row for an item is its label. Every accepted
label is also logged, with whether it came from a key or a click, to <set>_labels_events.log beside the
CSV, so any odd row can be traced. The server binds to the loopback address only, loads no outside
scripts or fonts, and reads and writes only the item file, the CSV and the log.

Keys: 1, 2, 3 (and 4 where a set has four labels) pick a label; Left and Right arrows go to the previous
or next item; N focuses the note box and Escape leaves it. There is no undo key: go back and change it.

Usage, from the repository root (the default port is 8791; pass another as the second argument):
    uv run --frozen python scripts/09_collapse_wild/label_app.py data/derived/09_collapse_wild/labels/novelty_dev_items.json
"""
import csv
import html
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from label_tool import LabelSet  # noqa: E402  (frozen; imported unchanged)

HOST = '127.0.0.1'
LOCK = threading.Lock()

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Labels: {set}</title>
<style>
body{{font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;margin:0;color:#222;background:#fafafa;display:flex}}
#side{{width:230px;height:100vh;overflow-y:auto;border-right:1px solid #ddd;background:#fff;flex:none;font-size:14px}}
#side div{{padding:5px 10px;border-bottom:1px solid #eee;cursor:pointer}}
#side div.sel{{background:#e8eef6}} #side .lab{{float:right;color:#555}} #side .rev{{color:#a60}}
#side div.todo{{color:#2a6;font-weight:bold}}
#main{{flex:1;max-width:860px;padding:16px 24px;height:100vh;overflow-y:auto;box-sizing:border-box}}
.target{{background:#fff;border:2px solid #345;padding:12px 14px;border-radius:6px;font-size:18px}}
.ctx li{{margin:6px 0;background:#fff;border:1px solid #ddd;padding:6px 10px;border-radius:4px;list-style:none}}
.ctx{{padding:0}} .labels button{{margin:4px 6px 4px 0;padding:8px 12px;font-size:15px}}
.labels button.on{{background:#345;color:#fff}} .meta{{color:#666;font-size:13px}}
#mode{{font-weight:bold}} #mode.review{{color:#a60}} #mode.new{{color:#2a6}}
#msg{{color:#b00;font-size:14px;min-height:1.2em}} textarea{{width:100%;height:40px}}
</style></head><body>
<div id="side"></div>
<div id="main">
<p class="meta"><span id="progress"></span></p>
<details><summary>Instructions</summary><div>{instructions}</div></details>
<p><span id="mode"></span> &nbsp; <span class="meta">Item <b id="iid"></b> <span id="inote"></span></span></p>
<div class="target" id="target"></div>
<p class="meta" id="curlab"></p>
<div class="labels" id="labels"></div>
<p id="msg"></p>
<p><textarea id="note" placeholder="Optional note (press N to type, Escape to leave)"></textarea>
<button id="savenote" onclick="saveNote()">Save note only</button></p>
<p class="meta" id="hist"></p>
<h4>Shown for comparison</h4><ul class="ctx" id="ctx"></ul>
<p class="meta">Keys: {keys}; Left/Right = previous/next item; N = note. Keys pressed with Cmd, Ctrl or Alt are
ignored. To change a label, go back to the item and pick another; the newest label counts.</p>
</div>
<script>
const LABELS = {labels};
let state = null, pos = -1, cur = null, busy = false;
function esc(t){{const d=document.createElement('div');d.textContent=t==null?'':t;return d.innerHTML;}}
function name(v){{const l=LABELS.find(x=>x.value===v);return l?l.key+'. '+l.value:v;}}
function msg(t){{document.getElementById('msg').textContent=t||'';}}
async function getState(){{ state = await (await fetch('/state')).json(); }}
function drawSide(){{
  const rows = state.done.map((it,i)=>'<div id="row'+i+'" onclick="go('+i+')">'+esc(it.id)
    +(it.revisions>0?' <span class="rev">(changed)</span>':'')+'<span class="lab">'+esc(name(it.label))+'</span></div>');
  if(state.next) rows.push('<div id="row'+state.done.length+'" class="todo" onclick="go('+state.done.length+')">Next: '+esc(state.next)+'</div>');
  document.getElementById('side').innerHTML = rows.join('');
  document.getElementById('progress').textContent = state.done.length+' of '+state.total+' labelled';
}}
async function go(i){{
  const n = state.done.length + (state.next?1:0);
  if(i<0||i>=n) return;
  pos = i; msg('');
  document.querySelectorAll('#side div').forEach(d=>d.classList.remove('sel'));
  const row=document.getElementById('row'+i); if(row){{row.classList.add('sel'); row.scrollIntoView({{block:'nearest'}});}}
  const id = i<state.done.length ? state.done[i].id : state.next;
  cur = await (await fetch('/item?id='+encodeURIComponent(id))).json();
  const m=document.getElementById('mode');
  if(cur.label){{ m.textContent='Reviewing a labelled item'; m.className='review'; }}
  else {{ m.textContent='New item'; m.className='new'; }}
  document.getElementById('iid').textContent=cur.id;
  document.getElementById('inote').textContent=cur.note||'';
  document.getElementById('target').innerHTML=esc(cur.target);
  document.getElementById('ctx').innerHTML=(cur.context||[]).map(c=>'<li>'+esc(c)+'</li>').join('')||'<li>(nothing found)</li>';
  document.getElementById('curlab').textContent = cur.label ? 'Current label: '+name(cur.label) : 'Not labelled yet';
  document.getElementById('note').value = cur.label_note||'';
  document.getElementById('savenote').style.display = cur.label ? '' : 'none';
  document.getElementById('hist').innerHTML = (cur.history||[]).length>1 ? 'History: '+cur.history.map(h=>esc(h.time.slice(11))+' '+esc(name(h.label))).join(' &rarr; ') : '';
  document.querySelectorAll('.labels button').forEach(b=>b.classList.toggle('on', b.dataset.v===cur.label));
}}
async function send(value, how){{
  if(busy||!cur) return;
  const note=document.getElementById('note').value;
  if(cur.label && value===cur.label && note===(cur.label_note||'')) {{ msg('That is already the label.'); return; }}
  busy=true;
  try{{
    const r = await fetch('/label',{{method:'POST',body:JSON.stringify({{id:cur.id,label:value,note:note,
      mode:cur.label?'change':'new',how:how}})}});
    const j = await r.json();
    if(!r.ok){{ msg(j.error||'Not saved.'); await getState(); drawSide(); await go(Math.min(pos, state.done.length)); return; }}
    const wasNew = !cur.label;
    await getState(); drawSide();
    if(wasNew) await go(state.done.length);   // move on to the next new item
    else await go(pos);
  }} finally {{ busy=false; }}
}}
function saveNote(){{ if(cur&&cur.label) send(cur.label,'note'); }}
document.getElementById('labels').innerHTML = LABELS.map(l=>'<button data-v="'+l.value+'" onclick="send(\\''+l.value+'\\',\\'click\\')">'+l.key+'. '+esc(l.text)+'</button>').join('');
document.addEventListener('keydown',e=>{{
  if(e.metaKey||e.ctrlKey||e.altKey||e.repeat) return;
  if(document.activeElement.id==='note'){{ if(e.key==='Escape') document.activeElement.blur(); return; }}
  if(e.key==='ArrowLeft'){{ e.preventDefault(); go(pos-1); return; }}
  if(e.key==='ArrowRight'){{ e.preventDefault(); go(pos+1); return; }}
  const l=LABELS.find(x=>x.key===e.key); if(l){{ e.preventDefault(); send(l.value,'key'); return; }}
  if(e.key==='n'||e.key==='N'){{ e.preventDefault(); document.getElementById('note').focus(); }}
}});
(async()=>{{ await getState(); drawSide(); await go(state.done.length); }})();
</script></body></html>"""


def read_rows(ls):
    """Every row of the labels CSV grouped by item (oldest first), and the order of first labelling."""
    rows, order = {}, []
    if ls.out.exists():
        with open(ls.out) as f:
            for r in csv.DictReader(f):
                if r['id'] not in rows:
                    order.append(r['id'])
                rows.setdefault(r['id'], []).append(r)
    return rows, order


def handler(ls):
    items = {it['id']: it for it in ls.spec['items']}
    log = ls.out.with_name(ls.out.stem + '_events.log')
    page = PAGE.format(set=html.escape(ls.spec['set']), instructions=ls.spec.get('instructions', ''),
                       labels=json.dumps(ls.spec['labels']),
                       keys=', '.join(f"{l['key']} = {html.escape(l['value'])}" for l in ls.spec['labels']))

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, obj, code=200, ctype='application/json'):
            data = (obj if isinstance(obj, str) else json.dumps(obj)).encode('utf8')
            self.send_response(code)
            self.send_header('Content-Type', ctype + '; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == '/':
                return self._send(page, ctype='text/html')
            rows, order = read_rows(ls)
            if u.path == '/state':
                done = [dict(id=i, label=rows[i][-1]['label'], revisions=len(rows[i]) - 1) for i in order if i in items]
                nxt = next((it['id'] for it in ls.spec['items'] if it['id'] not in rows), None)
                return self._send(dict(done=done, next=nxt, total=len(items)))
            if u.path == '/item':
                iid = parse_qs(u.query).get('id', [''])[0]
                if iid not in items:
                    return self._send({'error': 'unknown item'}, 404)
                h = rows.get(iid, [])
                return self._send(dict(items[iid], label=h[-1]['label'] if h else None,
                                       label_note=h[-1]['note'] if h else '',
                                       history=[dict(label=r['label'], time=r['time']) for r in h]))
            self.send_error(404)

        def do_POST(self):
            if urlparse(self.path).path != '/label':
                return self.send_error(404)
            try:
                r = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0)) or 0))
            except ValueError:
                return self._send({'error': 'bad request'}, 400)
            iid, label, note = r.get('id'), r.get('label'), (r.get('note') or '').replace('\n', ' ')
            mode, how = r.get('mode'), str(r.get('how', ''))[:10]
            if iid not in items or label not in ls.values or mode not in ('new', 'change'):
                return self._send({'error': 'bad request'}, 400)
            with LOCK:
                rows, _ = read_rows(ls)
                if mode == 'new' and iid in rows:
                    return self._send({'error': f'{iid} already has a label (another tab or a repeated key?). '
                                                'Nothing was saved; the page has been refreshed.'}, 409)
                if mode == 'change' and iid not in rows:
                    return self._send({'error': f'{iid} has no label yet. Nothing was saved.'}, 409)
                if mode == 'change' and rows[iid][-1]['label'] == label and rows[iid][-1]['note'] == note:
                    return self._send({'ok': True, 'unchanged': True})
                ls.add(iid, label, note)
                with open(log, 'a') as f:
                    f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{iid}\t{mode}\t{label}\t{how}\n")
            return self._send({'ok': True})
    return H


if __name__ == '__main__':
    ls = LabelSet(sys.argv[1])
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8791
    print(f"Labelling {ls.spec['set']}: open http://{HOST}:{port} in ONE browser tab. Labels go to {ls.out}. "
          "Ctrl-C stops.")
    ThreadingHTTPServer((HOST, port), handler(ls)).serve_forever()
