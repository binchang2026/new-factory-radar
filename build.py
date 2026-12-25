#!/usr/bin/env python3
"""新工廠雷達：抓官方「登記工廠名錄」，產生靜態網站到 _site/。
只放工廠名稱、縣市區、行業、產品、核准日期。負責人與電話讀進來就丟掉。"""
import csv, html, io, json, os, re, shutil, sys, time, zipfile
from collections import Counter
INDEX = 'https://www.ida.gov.tw/opendata/02/SDD6569.csv'
SITE = 'https://binchang2026.github.io/new-factory-radar/'
OUT = '_site'
E = lambda s: html.escape(str(s), quote=True)

GROUPS = [('北部', '北', ['臺北市', '新北市', '基隆市', '桃園市', '新竹市', '新竹縣', '宜蘭縣']), ('中部', '中', ['苗栗縣', '臺中市', '彰化縣', '南投縣', '雲林縣']),
          ('南部', '南', ['嘉義市', '嘉義縣', '臺南市', '高雄市', '屏東縣', '澎湖縣']), ('東部離島', '東', ['花蓮縣', '臺東縣', '金門縣', '連江縣'])]
# 縣市：短名、常用名、網址、電腦地圖位置（欄, 列）、手機地圖位置（欄, 列）
CTY = {'臺北市': ('北市', '台北市', 'taipei', 3.1, 0, 4, 0), '新北市': ('新北', '新北市', 'new-taipei', 3.45, 1, 3, 0), '基隆市': ('基隆', '基隆市', 'keelung', 4.15, 0, 5, 0), '桃園市': ('桃園', '桃園市', 'taoyuan', 2.4, 1, 2, 0), '新竹市': ('竹市', '新竹市', 'hsinchu-city', 1.5, 2, 1, 1),
       '新竹縣': ('竹縣', '新竹縣', 'hsinchu-county', 2.55, 2, 2, 1), '宜蘭縣': ('宜蘭', '宜蘭縣', 'yilan', 4, 2, 5, 1), '苗栗縣': ('苗栗', '苗栗縣', 'miaoli', 1.9, 3, 3, 1), '臺中市': ('台中', '台中市', 'taichung', 1.6, 4, 2, 2), '彰化縣': ('彰化', '彰化縣', 'changhua', 0.9, 5, 1, 2),
       '南投縣': ('南投', '南投縣', 'nantou', 1.95, 5, 3, 2), '雲林縣': ('雲林', '雲林縣', 'yunlin', 0.7, 6, 1, 3), '嘉義市': ('嘉市', '嘉義市', 'chiayi-city', 1.75, 6, 3, 3), '嘉義縣': ('嘉縣', '嘉義縣', 'chiayi-county', 0.7, 7, 2, 3), '臺南市': ('台南', '台南市', 'tainan', 0.6, 8, 1, 4), '高雄市': ('高雄', '高雄市', 'kaohsiung', 1.65, 8, 2, 4),
       '屏東縣': ('屏東', '屏東縣', 'pingtung', 2.2, 9, 3, 4), '澎湖縣': ('澎湖', '澎湖縣', 'penghu', 0, 4.2, 0, 2), '花蓮縣': ('花蓮', '花蓮縣', 'hualien', 3.6, 4.2, 5, 2), '臺東縣': ('台東', '台東縣', 'taitung', 3.1, 7, 5, 3), '金門縣': ('金門', '金門縣', 'kinmen', 0, 2.4, 0, 1), '連江縣': ('馬祖', '連江縣', 'lienchiang', 0, 0.6, 0, 0)}
# 行業：短名、常用名、網址
IND = {'25': ('金屬', '金屬製品', 'metal-products'), '29': ('機械', '機械設備', 'machinery'), '22': ('塑膠', '塑膠製品', 'plastics'), '08': ('食品', '食品', 'food'), '30': ('汽車', '汽車零件', 'auto-parts'), '31': ('車船', '自行車、機車與船舶', 'bikes-motorcycles-ships'),
       '28': ('電力', '電力設備', 'electrical-equipment'), '26': ('電子', '電子零組件', 'electronic-components'), '33': ('其他', '其他製造', 'other-manufacturing'), '27': ('電腦', '電腦、電子與光學', 'computers-optical'), '11': ('紡織', '紡織', 'textiles'), '23': ('礦物', '非金屬礦物（玻璃、水泥、陶瓷）', 'glass-cement-ceramics'),
       '19': ('化品', '化學製品（塗料、清潔、化粧品）', 'chemical-products'), '32': ('家具', '家具', 'furniture'), '24': ('鋼鐵', '基本金屬（鋼鐵、鋁、銅）', 'basic-metals'), '16': ('印刷', '印刷', 'printing'), '15': ('造紙', '紙與紙製品', 'paper'), '14': ('木竹', '木竹製品', 'wood-bamboo'), '21': ('橡膠', '橡膠製品', 'rubber'),
       '12': ('成衣', '成衣與服飾', 'apparel'), '18': ('化材', '化學材料與肥料', 'chemical-materials'), '13': ('皮革', '皮革與鞋材', 'leather'), '09': ('飲料', '飲料', 'beverages'), '20': ('藥品', '藥品與醫用化學', 'pharmaceuticals'), '17': ('石油', '石油與煤製品', 'petroleum'), '10': ('菸草', '菸草', 'tobacco')}

def fetch(url):
    import requests
    for n in range(4):
        try:
            r = requests.get(url, timeout=(12, 120), headers={'User-Agent': 'Mozilla/5.0 (compatible; new-factory-radar/1.0; open data)'})
            if r.status_code == 200: return r.content
            err = r.status_code
        except Exception as e: err = e
        time.sleep(5 * (n + 1))
    raise SystemExit(f'抓不到 {url}：{err}')
def text(b):
    for enc in ('utf-8-sig', 'cp950', 'big5hkscs'):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode('utf-8', 'replace')
def load():
    if len(sys.argv) > 1: return text(open(sys.argv[1], 'rb').read()), '2026-12-21'
    url = [r[-1] for r in csv.reader(io.StringIO(text(fetch(INDEX)))) if r and r[-1].startswith('http')][-1]
    z = zipfile.ZipFile(io.BytesIO(fetch(url))); i = max(z.infolist(), key=lambda i: i.file_size)
    return text(z.read(i)), '%04d-%02d-%02d' % i.date_time[:3]
def town(c, t):
    m = re.match('.{1,4}?區' if c.endswith('市') else '.{1,3}?[鄉鎮市]', t[3:]); return m[0] if m else ''
def parts(s, n): return list(dict.fromkeys(re.findall(r'(\d{%d})([^\d]+?)(?=、\d{%d}|、?$)' % (n, n), s)))

def parse(t):
    rows = list(csv.reader(io.StringIO(t))); h = [x.strip() for x in rows[0]]
    col = lambda k: next(i for i, x in enumerate(h) if k in x)
    N, K, A, T, D, I, P = map(col, ('工廠名稱', '登記編號', '工廠地址', '市鎮鄉村里', '登記核准日期', '產業類別', '主要產品')); out = []
    for r in rows[1:]:
        if len(r) < len(h): continue
        d = r[D].strip(); a = (r[T] or r[A]).strip(); a = a if a[:3] in CTY else re.sub('^.*?科學園區', '', r[A].strip()); c = a[:3]
        if not re.fullmatch(r'\d{7}', d) or c not in CTY: continue
        out.append({'n': re.sub(r'\s+', '', r[N]), 'c': c, 't': town(c, a), 'd': f'{int(d[:3]) + 1911}-{d[3:5]}-{d[5:]}', 's': int(r[K].strip().upper().startswith('S')), 'i': list(dict.fromkeys(x for x, _ in parts(r[I], 2) if x in IND)), 'p': list(dict.fromkeys(y.strip() for _, y in parts(r[P], 3)))})
    return out, len(rows) - 1

import hashlib
VER = hashlib.sha1(open('src/style.css', 'rb').read() + open('src/app.js', 'rb').read()).hexdigest()[:8]

def main():
    raw, fdate = load(); rows, total = parse(raw)
    if len(sys.argv) == 1 and total < 80000: raise SystemExit(f'筆數不對：{total}')
    top = max(r['d'] for r in rows); y, m = int(top[:4]), int(top[5:7])
    if int(top[8:]) < 25: m -= 1            # 那個月還沒結束，就用上一個完整的月份
    if m == 0: y, m = y - 1, 12
    months = []
    for k in range(11, -1, -1):
        q = y * 12 + m - 1 - k; months.append(f'{q // 12}-{q % 12 + 1:02d}')
    M = months[-1]; year = [r for r in rows if months[0] <= r['d'][:7] <= M]; year.sort(key=lambda r: (r['d'], r['n']), reverse=True)
    now = [r for r in year if r['d'][:7] == M]; new = [r for r in now if not r['s']]
    if len(new) < 50 and len(sys.argv) == 1: raise SystemExit(f'{M} 只有 {len(new)} 家，先不更新')
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree('src/static', OUT); shutil.copy('src/style.css', OUT); shutil.copy('src/app.js', OUT)
    ctx = dict(M=M, ym=f'{y} 年 {m} 月', m=m, fdate=fdate, months=months, now=now, new=new, year=year)
    cc = Counter(r['c'] for r in new); ic = Counter(i for r in new for i in r['i']); ctx.update(cc=cc, ic=ic)
    assert sum(cc.values()) == len(new) and all(n == sum(i in r['i'] for r in new) for i, n in ic.items()), '加總對不起來'
    ctx['inds'] = sorted({i for r in year for i in r['i']}, key=lambda i: list(IND).index(i))
    urls = ['']; order = [('c', c) for g in GROUPS for c in g[2]] + [('i', i) for i in ctx['inds']]
    slug = lambda a, k: (CTY[k][2] if a == 'c' else IND[k][2]) + '.html'
    open(f'{OUT}/index.html', 'w', encoding='utf-8').write(home(ctx))
    for n, (a, k) in enumerate(order):
        open(f'{OUT}/{slug(a, k)}', 'w', encoding='utf-8').write(page(ctx, a, k, slug(*order[n - 1]), slug(*order[(n + 1) % len(order)]))); urls.append(slug(a, k))
    open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{fdate}</lastmod></url>' for u in urls) + '</urlset>\n')
    open(f'{OUT}/llms.txt', 'w', encoding='utf-8').write(f'# 新工廠雷達\n\n> {ctx["ym"]}全台新登記工廠 {len(new)} 家，另有原有工廠補登記 {len(now) - len(new)} 家。依縣市與行業列出名單，每月更新。資料來源：經濟部產業發展署登記工廠名錄，檔案日期 {fdate}。\n\n' + '\n'.join(f'- [{(CTY[k][1] if a == "c" else IND[k][1])}新工廠名單]({SITE}{slug(a, k)})' for a, k in order) + '\n')
    meta = {'month': M, 'new': len(new), 'resubmitted': len(now) - len(new), 'file_date': fdate, 'total': total, 'by_county': {CTY[c][2]: n for c, n in cc.most_common()}, 'by_industry': {i: n for i, n in ic.most_common()}}
    open(f'{OUT}/{KEY}.txt', 'w').write(KEY)
    json.dump(meta, open('latest.json', 'w'), ensure_ascii=False, indent=1); shutil.copy('latest.json', OUT); print(meta)

VC = "<script>(function(){try{var S='newfactory',q=location.search;if(/[?&]nt=1/.test(q))localStorage.setItem('vc-nt','1');if(localStorage.getItem('vc-nt'))return;var d=new Date().toLocaleDateString('sv-SE',{timeZone:'Asia/Taipei'}),k='vc-'+S+'-'+d;if(localStorage.getItem(k))return;localStorage.setItem(k,'1');fetch('https://script.google.com/macros/s/AKfycbwaaGDeiywcLvpfQLHhl3dVi9zabM7cCq-796dW2G9WqoSPL6oQMo26179zSe8xPeps/exec',{method:'POST',mode:'no-cors',keepalive:true,body:JSON.stringify({s:S})}).catch(function(){})}catch(e){}})()</script>"
KEY = '4d90ab3c71e84f52b6087e21c9f3da58'
def head(title, desc, path, ld):
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}og.png"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#FFC629"><link rel="icon" href="icon.svg" type="image/svg+xml"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500;700;900&family=Noto+Sans+TC:wght@400;700;900&display=swap"><link rel="stylesheet" href="style.css?v={VER}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script><script>document.documentElement.classList.add('js')</script></head>'''
def info(x):
    return f'''<dialog id="info"><h2>這份名單怎麼來的</h2><dl><dt>來源</dt><dd>經濟部產業發展署「登記工廠名錄」，檔案日期 {x['fdate']}。依<a href="https://data.gov.tw/license" rel="noopener">政府資料開放授權條款第 1 版</a>使用，這裡只做整理。</dd>
<dt><i class="sq"></i>新登記</dt><dd>當月第一次拿到工廠登記的工廠。可能是新蓋，也可能是搬遷、擴廠後的新廠。</dd><dt><i class="ci"></i>補登記</dt><dd>特定工廠登記。工廠原本就在運作，改善環保、消防後來補登記。</dd>
<dt>沒列到的</dt><dd>官方名錄只有目前生產中的工廠，所以越早的月份會少算一些。</dd><dt>要更正</dt><dd>名單照官方資料，請向工廠所在地縣市政府更正，下次更新就會跟著改。</dd><dt>也做了</dt><dd><a href="https://binchang2026.github.io/export-per-kilo/">出口一公斤</a>、<a href="https://binchang2026.github.io/factory-abacus/">工廠算盤</a></dd></dl><button type="button" class="x" data-close>知道了</button></dialog>'''
def foot(x): return f'<p class="ft">資料：經濟部產業發展署，{x["fdate"]}<button type="button" data-info>資料說明</button><a href="https://opsprooflab.github.io/author.html" rel="author noopener">Bin Chang</a><button type="button" class="tk" data-talk>留話給我</button></p>'

def building(n, big):
    """一座工廠：家數越多，越高、越寬、屋頂越多"""
    if not n: return '<svg viewBox="0 0 100 48" aria-hidden="true"><path class="lot0" d="M22 46V34h56v12"/></svg>'
    q = (n / big) ** .5; h = 9 + 23 * q; t = 48 - h; k = 2 + round(3 * q); w = 28 + 46 * q; x = 46 - w / 2; s = w / k
    saw = ''.join(f'L{x + s * j:.1f} {t:.1f}L{x + s * (j + 1):.1f} {t - 7:.1f}V{t:.1f}' for j in range(k)); win = ''.join(f'<path class="wn" d="M{x + s * j + 3:.1f} {t + 5:.1f}h{s - 6:.1f}v5h-{s - 6:.1f}z"/>' for j in range(k)) if h > 14 else ''
    return f'<svg viewBox="0 0 100 48" aria-hidden="true"><path class="sd" d="M{x + w:.1f} {t:.1f}l8 -5V43l-8 5z"/><path class="ch" d="M{x + w - 8:.1f} {t - 15:.1f}h5v14h-5z"/><path class="fr" d="M{x:.1f} 48V{t:.1f}{saw}V48z"/>{win}</svg>'
def home(x):
    cc = x['cc']; big = max(cc.values()); n = len(x['new']); sp = len(x['now']) - n; best = cc.most_common(1)[0][0]; lots = ''; data = {}
    for c, (s, full, slug, cx, cy, mx, my) in sorted(CTY.items(), key=lambda kv: (kv[1][4], kv[1][3])):
        R = [r for r in x['new'] if r['c'] == c]; last = R or [r for r in x['year'] if r['c'] == c and not r['s']]
        data[slug] = {'n': full, 'k': len(R), 's': sum(r['c'] == c and r['s'] for r in x['now']), 'i': [[IND[i][1].split('（')[0], v] for i, v in Counter(i for r in R for i in r['i']).most_common(3)], 'r': [[r['d'][5:].replace('-', '/'), r['n'], r['t']] for r in last[:7]]}
        lots += f'<a class="lot{" on" if c == best else ""}" href="{slug}.html" data-c="{slug}" style="--x:{cx};--y0:{cy};--mx:{mx};--my:{my}" aria-label="{full} {len(R)} 家">{building(len(R), big)}<span>{s}<b>{len(R)}</b></span></a>'
    chips = ''.join(f'<a href="{IND[i][2]}.html">{IND[i][0]}<b>{x["ic"][i]}</b></a>' for i in sorted(x['inds'], key=lambda i: -x['ic'][i]))
    title = f'新工廠雷達｜{x["ym"]}全台新登記工廠 {n} 家，依縣市與行業查名單'; desc = f'{x["ym"]}全台有 {n} 家工廠新登記，最多的是{"、".join(f"{CTY[c][1]} {v} 家" for c, v in cc.most_common(3))}。點縣市或行業看工廠名稱、地區、產品，免費複製到 Excel。'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'WebSite', 'name': '新工廠雷達', 'url': SITE, 'inLanguage': 'zh-Hant-TW'}, {'@type': 'Dataset', 'name': f'{x["ym"]}全台新登記工廠名單', 'description': desc, 'url': SITE, 'license': 'https://data.gov.tw/license', 'isBasedOn': 'https://data.gov.tw/dataset/6569', 'temporalCoverage': x['M'], 'spatialCoverage': '臺灣', 'dateModified': x['fdate'], 'creator': {'@type': 'Person', 'name': 'Bin Chang'}}]}
    return head(title, desc, '', ld) + f'''<body class="home"><header class="hd"><p class="bd">新工廠雷達</p><h1><span>{x['ym']}，全台多了</span><b class="num" data-n="{n}">{n}</b><span>家新登記工廠</span></h1><p class="ld">賣設備、跑物流、蓋廠房，先看新工廠開在哪。</p></header>
<nav class="ich" aria-label="依行業看"><p>依行業看</p><div>{chips}</div></nav>
<main class="map"><div class="mp" role="group" aria-label="點縣市看名單">{lots}</div><p class="tip">點一個縣市</p></main>
<section class="pn" id="pn" aria-live="polite"></section><footer>{foot(x)}</footer>{info(x)}
<script id="d" type="application/json">{json.dumps({'m': x['m'], 'best': CTY[best][2], 'c': data}, ensure_ascii=False).replace('</', '<\\/')}</script><script src="app.js?v={VER}"></script><script src="talk.js?v=f9d486c8" data-site="radar"></script>{VC}</body></html>'''

def page(x, a, k, prev, nxt):
    name, slug = (CTY[k][1], CTY[k][2]) if a == 'c' else (IND[k][1].split('（')[0], IND[k][2]); full = name if a == 'c' else IND[k][1]
    mine = (lambda r: r['c'] == k) if a == 'c' else (lambda r: k in r['i']); R = [r for r in x['now'] if mine(r)]; n = sum(not r['s'] for r in R); Y = [r for r in x['year'] if mine(r)]; ext = len(R) < 5
    if ext: R = Y[:max(8, len(R))]
    ol = ''
    for g, one, cs in GROUPS:
        ol += f'<div class="g{" cur" if a == "c" and k in cs else ""}"><p data-1="{one}"><b>{g}</b><i>{sum(x["cc"][c] for c in cs)}</i></p><div>' + ''.join(f'<a href="{CTY[c][2]}.html"{" aria-current=page" if c == k else ""} title="{CTY[c][1]} {x["cc"][c]} 家">{CTY[c][0]}</a>' for c in cs) + '</div></div>'
    ol += f'<div class="g gi{" cur" if a == "i" else ""}"><p data-1="業"><b>行業</b><i>{len(x["inds"])}</i></p><div>' + ''.join(f'<a href="{IND[i][2]}.html"{" aria-current=page" if i == k else ""} title="{IND[i][1]} {x["ic"][i]} 家">{IND[i][0]}</a>' for i in x['inds']) + '</div></div>'
    keys = Counter(q for r in R for q in (r['i'] if a == 'c' else [r['c']])); lab = lambda q: IND[q][1].split('（')[0] if a == 'c' else CTY[q][1]
    side = ''.join(f'<li><button type="button" data-f="{q}"><span>{lab(q)}</span><b></b><i></i></button></li>' for q, _ in keys.most_common())
    li = ''.join(f'<li data-s="{r["s"]}" data-k="{" ".join(r["i"]) if a == "c" else r["c"]}" data-i="{E("、".join(IND[i][1] for i in r["i"]))}" data-c="{CTY[r["c"]][1]}"><button type="button"><time datetime="{r["d"]}">{r["d"][5:].replace("-", "/")}</time><b>{E(r["n"])}</b><span>{"" if a == "c" else CTY[r["c"]][0] + " "}{E(r["t"])}</span><em>{E("、".join(r["p"]))}</em></button></li>' for r in R)
    tr = [[sum(r['d'][:7] == q and r['s'] == z for r in Y) for z in (0, 1)] for q in x['months']]
    title = f'{name}新工廠名單｜{x["ym"]}新登記 {n} 家｜新工廠雷達'; tops = '、'.join(f'{lab(q)} {v} 家' for q, v in Counter(q for r in R if not r['s'] and r['d'][:7] == x['M'] for q in (r['i'] if a == 'c' else [r['c']])).most_common(3))
    desc = f'{x["ym"]}{full}新登記工廠 {n} 家' + (f'，最多的是{tops}' if tops else '') + '。列出工廠名稱、地區、產品與核准日期，免費複製到 Excel，每月更新。'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': '新工廠雷達', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': f'{name}新工廠名單', 'item': f'{SITE}{slug}.html'}]}, {'@type': 'ItemList', 'name': title, 'numberOfItems': len(R), 'itemListElement': [{'@type': 'ListItem', 'position': j + 1, 'name': r['n']} for j, r in enumerate(R[:50])]}]}
    return head(title, desc, f'{slug}.html', ld) + f'''<body class="lst" data-name="{name}" data-m="{x['m']}" data-axis="{a}"{' data-ext' if ext else ''}><header class="z1"><a class="bk" href="./">← 首頁</a><h1>{name}<b>{n}</b>家</h1><p>{x['ym']}新登記</p></header>
<nav class="z2" aria-label="縣市與行業"><div class="beam" aria-hidden="true"><svg class="hook" viewBox="0 0 40 34"><path d="M6 0h28v7H6z"/><path d="M20 7v11m0 0a6 6 0 1 1-6 6" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg></div>{ol}</nav>
<div class="tabs" role="tablist"><button type="button" data-t="3">{'行業' if a == 'c' else '縣市'}</button><button type="button" data-t="4" class="on">名單</button><button type="button" data-t="5">細節</button></div>
<section class="z3"><h2>{'哪種工廠' if a == 'c' else '在哪個縣市'}</h2><ul class="fl"><li><button type="button" data-f="" class="on"><span>全部</span><b></b><i></i></button></li>{side}</ul><div class="pg"></div></section>
<section class="z4" id="box"><div class="bar"><div class="ty"><button type="button" data-s="0"><i class="sq"></i>新登記<b></b></button><button type="button" data-s="1"><i class="ci"></i>補登記<b></b></button></div><div class="pg"></div><span data-b="FS"></span></div><h2 class="sr">{name}新工廠名單</h2>{f'<p class="ex">{x["m"]} 月家數少，連同前幾個月一起列。</p>' if ext else ''}<ol class="rows">{li}</ol><p class="no" hidden>這個條件沒有工廠。</p></section>
<section class="z5"><div class="dt"></div><div class="tr" data-t='{json.dumps(tr)}' data-m='{json.dumps(x["months"])}'><h2>近 12 個月</h2><div class="bs"></div></div></section>
<footer class="z6"><a data-b="PV" href="{prev}">上一頁</a><span data-b="CP"></span><a data-b="NX" href="{nxt}">下一頁</a>{foot(x)}</footer>{info(x)}<p class="toast" role="status"></p><script src="app.js?v={VER}"></script><script src="talk.js?v=f9d486c8" data-site="radar"></script>{VC}</body></html>'''
if __name__ == '__main__': main()
