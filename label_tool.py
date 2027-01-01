"""정답 라벨링 화면 (내 컴퓨터에서만 열린다)

실행: python label_tool.py            생존 게임 정답 (data/gold_genre.xlsx)
      python label_tool.py --dev      2026년 게임 전체 연습용 (data/dev_all.xlsx, 먼저 sample_all.py)
      python label_tool.py --all      2026년 게임 전체 정답 (data/gold_all.xlsx)
      뒤에 --review를 붙이면 두 사람의 답이 갈린 리뷰만 다시 본다
결과: 위의 파일에 바로 저장. 중간에 꺼도 이어서 할 수 있다

- 저장할 때 엑셀에서 이 파일이 열려 있으면 안 된다
- 추천 여부와 LLM의 답은 보여 주지 않는다. 보면 판단이 끌려간다
"""
import json
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
REVIEW = '--review' in sys.argv
NAME, CRITERIA_FILE, PORT = (('dev_all', 'all_attributes.json', 8772) if '--dev' in sys.argv else
                             ('gold_all', 'all_attributes.json', 8774) if '--all' in sys.argv else ('gold_genre', 'genre_attributes.json', 8770))
PORT += REVIEW
PATH = ROOT / 'data' / f'{NAME}.xlsx'
REVIEW_PATH = ROOT / 'data' / f'{NAME}_review.json'  # 갈린 종류와 이유. 누구의 답인지는 적지 않는다
URL = f'http://127.0.0.1:{PORT}'
CRITERIA = json.loads((ROOT / CRITERIA_FILE).read_text(encoding='utf-8'))
NONE, UNSURE = '불만 없음', '애매함'
LABELS = [*((c['name'], c['definition']) for c in CRITERIA['categories']),
          (NONE, '칭찬, 농담, 이유 없는 욕. 내용이 없을 때도'), (UNSURE, '도저히 모르겠을 때. 채점에서 뺀다')]
NAMES = [name for name, _ in LABELS]
KEYS = [*(c.get('key', key) for c, key in zip(CRITERIA['categories'], '1234567890-QWERT')), *'NX']
RULES = [*(['"무기가 없다", "못 죽인다"는 전투·밸런스'] if NAME == 'gold_genre' else []), *CRITERIA['rules']]
LOCK = threading.Lock()


def columns(sheet):
    return {cell.value: cell.column for cell in sheet[1]}


def read():
    sheet = load_workbook(PATH).worksheets[0]
    at = columns(sheet)
    rows = [{'n': sheet.cell(r, at['번호']).value, 'game': sheet.cell(r, at['게임']).value, 'text': sheet.cell(r, at['리뷰']).value,
             'picks': [name for name in NAMES if sheet.cell(r, at[name]).value in (1, '1')]} for r in range(2, sheet.max_row + 1)]
    if not REVIEW:
        return [{**row, 'done': bool(row['picks'])} for row in rows]
    review = {item['n']: item for item in json.loads(REVIEW_PATH.read_text(encoding='utf-8'))}
    # 아직 안 본 것은 갈린 종류를 비워 둔다. 원래 답을 보여 주면 그쪽으로 끌려간다
    return [{**row, **review[row['n']], 'picks': row['picks'] if review[row['n']]['done'] else review[row['n']]['agreed']}
            for row in rows if row['n'] in review]


def mark(n):
    review = json.loads(REVIEW_PATH.read_text(encoding='utf-8'))
    next(item for item in review if item['n'] == n)['done'] = True
    temp = REVIEW_PATH.with_suffix('.saving')
    temp.write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(temp, REVIEW_PATH)


def save(n, picks):
    if not picks or any(p not in NAMES for p in picks) or (len(picks) > 1 and {NONE, UNSURE} & set(picks)):
        raise ValueError('고른 값이 잘못됐어요.')
    with LOCK:
        book = load_workbook(PATH)
        sheet = book.worksheets[0]
        at = columns(sheet)
        row = next((r for r in range(2, sheet.max_row + 1) if sheet.cell(r, at['번호']).value == n), None)
        if row is None:
            raise ValueError('없는 번호예요.')
        for name in NAMES:
            sheet.cell(row, at[name]).value = 1 if name in picks else None
        temp = PATH.with_name(f'{NAME}.saving.xlsx')  # 저장하다 꺼져도 원래 파일이 깨지지 않는다
        book.save(temp)
        for attempt in range(5):
            try:
                os.replace(temp, PATH)
                if REVIEW:
                    mark(n)
                return
            except PermissionError:
                time.sleep(0.2)
        temp.unlink(missing_ok=True)
        raise PermissionError(f'엑셀에서 {PATH.name}가 열려 있어요. 엑셀을 닫고 다시 Enter를 눌러 주세요.')


PAGE = r"""<!doctype html>
<html lang="ko"><meta charset="utf-8"><title>라벨링</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box;margin:0}
body{height:100vh;display:grid;grid-template-rows:auto 1fr auto;background:#1b2838;color:#c6d4df;font:16px/1.6 'Noto Sans KR','Malgun Gothic',sans-serif;word-break:keep-all;overflow-wrap:anywhere}
header,footer{display:flex;align-items:center;gap:16px;padding:12px 24px;background:#171a21}
header b{color:#fff}progress{flex:1;height:8px;accent-color:#66c0f4}.sub{color:#9fb0bf;font-size:14px}
main{display:grid;grid-template-columns:minmax(0,1fr) 500px;gap:12px;padding:12px 24px;min-height:0}
section{overflow:auto;padding:24px;background:#16202d;border-radius:3px}
section+section{padding:12px}h1{color:#fff;font-size:20px;font-weight:600}#text{margin-top:14px;font-size:19px;line-height:1.75;white-space:pre-wrap}
button{font:inherit;color:#67c1f5;background:rgba(103,193,245,.16);border:0;border-radius:2px;cursor:pointer}
button:hover{background:rgba(103,193,245,.3)}:focus-visible{outline:2px solid #fff;outline-offset:2px}
.pick{display:grid;grid-template-columns:30px 1fr;gap:0 10px;width:100%;margin-bottom:4px;padding:4px 10px;text-align:left;background:#22303f;color:#c6d4df;font-size:15px;line-height:1.35}
.pick kbd{grid-row:span 2;align-self:center;height:28px;border:1px solid #4b6478;border-radius:3px;text-align:center;font:600 15px/26px sans-serif}
.pick small{color:#9fb0bf;font-size:12.5px}.pick[aria-pressed=true]{background:#d9693d;color:#111820;font-weight:700}
.pick[aria-pressed=true] small{color:#111820;font-weight:400}.pick[aria-pressed=true] kbd{border-color:#111820}
.pick.end[aria-pressed=true]{background:#66c0f4}.gap{height:6px}
footer button{padding:9px 18px}#go{background:#66c0f4;color:#111820;font-weight:700}#say{flex:1;color:#fff}#say.bad{color:#ff9d76;font-weight:600}
#split{display:grid;gap:8px;margin-top:16px}#split:empty{display:none}#split div{padding:8px 16px;border-left:3px solid #66c0f4;background:#22303f;font-size:15px}#split b{color:#fff}#split p{margin-top:2px}#split nav{display:flex;gap:8px;margin-top:8px}#split nav button{padding:2px 16px;font-size:14px}#split nav button[aria-pressed=true]{background:#d9693d;color:#111820;font-weight:700}#split nav button+button[aria-pressed=true]{background:#66c0f4}#split i{display:inline-block;min-width:76px;color:#67c1f5;font-style:normal}
.pick.split{outline:2px dashed #66c0f4;outline-offset:-2px}
details{margin-top:12px;font-size:14px}summary{cursor:pointer;color:#67c1f5}li{margin-top:5px}ul{padding-left:18px}
@media(max-height:820px){.pick{grid-template-columns:30px 118px 1fr;align-items:center;margin-bottom:3px;padding:3px 8px}.pick kbd{grid-row:auto;height:24px;line-height:22px}.pick small{line-height:1.3}main{padding:8px 24px}header,footer{padding:8px 24px}}
main.wide{grid-template-columns:minmax(0,1fr) 360px 500px}main.wide details{margin:0;font-size:15px}main.wide li{margin-top:12px}
@media(max-width:900px){body{height:auto}main{grid-template-columns:1fr}}
</style>
<header><b id="count"></b><progress id="bar"></progress><span class="sub" id="left"></span></header>
<main><section><h1 id="game"></h1><div id="split"></div><p id="text"></p></section><section><div id="picks"></div><details open><summary>헷갈릴 때의 규칙</summary><ul id="rules"></ul></details></section></main>
<footer><button id="back">← 이전</button><button id="next">다음 →</button><button id="todo">안 한 리뷰로</button><span id="say" role="status"></span><button id="go">저장하고 다음 (Enter)</button></footer>
<script>
const $=id=>document.getElementById(id), END=['불만 없음','애매함'];
const code=k=>k==='-'?'Minus':/\d/.test(k)?'Digit'+k:'Key'+k;
let D,CODES,i=0,now=new Set(),seen=new Set(),busy=false,times=[],shown=0;
const done=()=>D.rows.filter(r=>r.done).length, same=()=>[...now].sort().join()===[...D.rows[i].picks].sort().join();
const left=()=>END.some(e=>now.has(e))?[]:(D.rows[i].split||[]).filter(s=>s.no&&!seen.has(s.name)).map(s=>s.name); // 아직 고를지 뺄지 안 정한 것
function say(t,bad){$('say').textContent=t||'';$('say').className=bad?'bad':''}
function buttons(){[...document.querySelectorAll('.pick')].forEach((b,k)=>b.setAttribute('aria-pressed',now.has(D.labels[k][0])));
  [...$('split').children].forEach((d,j)=>{const n=D.rows[i].split[j].name;[...d.querySelectorAll('button')].forEach((b,k)=>b.setAttribute('aria-pressed',k?seen.has(n)&&!now.has(n):now.has(n)))})}
function why(r){const L=r.split||[];$('split').replaceChildren(...L.map(s=>{const d=document.createElement('div');d.append(Object.assign(document.createElement('b'),{textContent:s.name}));
  [['고를 이유',s.yes],['뺄 이유',s.no]].forEach(([k,t])=>{if(!t)return;const p=document.createElement('p');p.append(Object.assign(document.createElement('i'),{textContent:k}),t);d.append(p)});
  const w=document.createElement('nav');['고르기','빼기'].slice(0,s.no?2:1).forEach((t,k)=>{const b=Object.assign(document.createElement('button'),{textContent:t});b.onclick=()=>{if(now.has(s.name)!==!k)toggle(s.name);seen.add(s.name);buttons();b.blur()};w.append(b)});d.append(w);return d}));
  [...document.querySelectorAll('.pick')].forEach((b,k)=>b.classList.toggle('split',L.some(s=>s.name===D.labels[k][0])))}
function show(k){i=Math.max(0,Math.min(D.rows.length-1,k));const r=D.rows[i];now=new Set(r.picks);seen=new Set(r.done?(r.split||[]).map(s=>s.name):[]);$('game').textContent=`${r.n}번 · ${r.game}`;$('text').textContent=r.text;why(r);
  document.querySelector('main section').scrollTop=0;const n=done(),t=D.rows.length;$('count').textContent=`${n} / ${t}건`;$('bar').max=t;$('bar').value=n;
  const m=[...times].sort((a,b)=>a-b)[times.length>>1];$('left').textContent=n===t?'다 했어요!':times.length>4?`이 속도면 약 ${Math.max(1,Math.round(m*(t-n)/60))}분 남음`:'';shown=Date.now();buttons()}
function toggle(name){seen.add(name);if(now.has(name))now.delete(name);else{if(END.includes(name))now.clear();else END.forEach(e=>now.delete(e));now.add(name)}say('');buttons()}
async function keep(){if(!now.size||busy)return false;if(same()&&D.rows[i].done)return true;busy=true;
  try{const picks=D.labels.map(l=>l[0]).filter(n=>now.has(n)),r=await fetch('/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({n:D.rows[i].n,picks})});
    if(!r.ok)throw new Error((await r.json()).error);const fresh=!D.rows[i].done;D.rows[i].picks=picks;D.rows[i].done=true;if(fresh)times.push(Math.min(300,(Date.now()-shown)/1000));return true}
  catch(e){say(e instanceof TypeError?'저장하지 못했어요. 터미널이 켜져 있는지 봐 주세요.':e.message,true);return false}finally{busy=false}}
async function enter(){if(!now.size)return say('하나는 골라 주세요. 불만이 없으면 N',true);if(left().length)return say(`${left().join(', ')}: 고를지 뺄지 정해 주세요. 번호를 두 번 누르면 빼기`,true);if(busy||!await keep())return;
  const n=D.rows[i].n;if(done()===D.rows.length){show(i);return say(`${D.rows.length}건을 모두 했어요. 이 창을 닫아도 돼요.`)}
  if(i<D.rows.length-1){show(i+1);return say(`${n}번 저장`)}
  show(D.rows.findIndex(r=>!r.done));say(`${n}번 저장. 건너뛴 리뷰가 ${D.rows.length-done()}건 남아서 그리로 왔어요.`)}
async function move(k){if(busy)return;if(now.size&&!left().length&&!(same()&&D.rows[i].done)&&!await keep())return;show(k);say('')}
const todo=()=>{const k=D.rows.findIndex(r=>!r.done);k<0?say('안 한 리뷰가 없어요.'):move(k)};
addEventListener('keydown',e=>{if(!D||e.ctrlKey||e.metaKey||e.altKey)return;const c=e.code.replace('NumpadSubtract','Minus').replace(/^Numpad(\d)$/,'Digit$1'),k=CODES.indexOf(c);
  if(k>=0){e.preventDefault();if(!e.repeat)toggle(D.labels[k][0])}else if(c==='Enter'||c==='NumpadEnter'){e.preventDefault();if(!e.repeat)enter()}
  else if(c==='ArrowLeft'){e.preventDefault();move(i-1)}else if(c==='ArrowRight'){e.preventDefault();move(i+1)}});
addEventListener('beforeunload',e=>{if(D&&now.size&&!same())e.preventDefault()});
fetch('/data').then(r=>r.json()).then(d=>{D=d;CODES=D.keys.map(code);const last=D.labels.length-2;D.labels.forEach(([name,text],k)=>{if(k===last)$('picks').append(Object.assign(document.createElement('div'),{className:'gap'}));
  const b=document.createElement('button');b.className='pick'+(k>=last?' end':'');b.append(Object.assign(document.createElement('kbd'),{textContent:D.keys[k]}),Object.assign(document.createElement('span'),{textContent:name}),Object.assign(document.createElement('small'),{textContent:text}));
  b.onclick=()=>{toggle(name);b.blur()};$('picks').append(b)});D.rules.forEach(t=>$('rules').append(Object.assign(document.createElement('li'),{textContent:t})));
  const k=D.rows.findIndex(r=>!r.done);show(k<0?0:k)});
if(innerWidth>=1500){const box=document.createElement('section'),picks=$('picks').parentElement;box.append(document.querySelector('details'));picks.before(box);picks.parentElement.classList.add('wide')} // 넓은 화면에서는 규칙을 가운데에 따로 둔다
$('go').onclick=enter;$('back').onclick=()=>move(i-1);$('next').onclick=()=>move(i+1);$('todo').onclick=todo;
</script></html>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind='application/json'):
        data = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', f'{kind}; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self' 'unsafe-inline'")  # 바깥으로 아무것도 보내지 않는다
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        """이 화면에서 온 요청만 받는다"""
        return self.headers.get('Host') == f'127.0.0.1:{PORT}' and self.headers.get('Origin', URL) == URL

    def do_GET(self):
        if not self.local():
            self.reply(403, {'error': '열 수 없어요.'})
        elif self.path == '/':
            self.reply(200, PAGE, 'text/html')
        elif self.path == '/data':
            with LOCK:
                self.reply(200, {'rows': read(), 'labels': LABELS, 'keys': KEYS, 'rules': RULES})
        else:
            self.reply(404, {'error': '없는 주소예요.'})

    def do_POST(self):
        if not self.local() or self.path != '/save':
            return self.reply(403, {'error': '열 수 없어요.'})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            save(body['n'], body['picks'])
            self.reply(200, {'ok': True})
        except (ValueError, KeyError, TypeError, OSError) as e:
            self.reply(409, {'error': str(e) or '저장하지 못했어요.'})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'  # 윈도우에서는 True면 두 번 켜질 수 있다


def main():
    if not PATH.exists():
        raise SystemExit(f'파일이 없습니다: data/{PATH.name}. 먼저 python {"sample_gold_genre.py" if NAME == "gold_genre" else "sample_all.py"}')
    if REVIEW and not REVIEW_PATH.exists():
        raise SystemExit(f'파일이 없습니다: data/{REVIEW_PATH.name}. 답이 갈린 리뷰의 목록이 필요합니다')
    try:
        server = Server(('127.0.0.1', PORT), Handler)
    except OSError:
        webbrowser.open(URL)
        raise SystemExit(f'이미 켜져 있어요: {URL}')
    print(f'라벨링 화면: {URL}\n끝나면 이 창에서 Ctrl + C', flush=True)
    webbrowser.open(URL)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n끝냈어요. 적은 것은 모두 저장돼 있어요.')


if __name__ == '__main__':
    main()
