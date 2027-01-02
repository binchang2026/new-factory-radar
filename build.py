#!/usr/bin/env python3
"""新工廠雷達：抓官方「登記工廠名錄」，產生靜態網站到 _site/。
網頁只放工廠名稱、縣市區、行業、產品、核准日期；api/ 多一個公司統編。負責人與電話讀進來就丟掉。"""
import csv, gzip, html, io, json, os, re, shutil, sys, time, zipfile
from collections import Counter
INDEX = 'https://www.ida.gov.tw/opendata/02/SDD6569.csv'
SITE = 'https://binchang2026.github.io/new-factory-radar/'
PAGES_DAY = '2027-01-02'      # 版面或文字最後一次改的日子；改了頁面就改這裡。網站地圖的更新日＝資料日期和這個日子取晚的，不會寫到未來
def lm(d): return max(d, min(PAGES_DAY, time.strftime('%Y-%m-%d', time.gmtime(time.time() + 28800))))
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
    for n in range(8):      # 官方網站有時早上連不上：最多等約 7 分鐘再放棄（12/27 排程失敗過一次）
        try:
            r = requests.get(url, timeout=(12, 120), headers={'User-Agent': 'Mozilla/5.0 (compatible; new-factory-radar/1.0; open data)'})
            if r.status_code == 200: return r.content
            err = r.status_code
            if err in (401, 403, 404, 410): break      # 12/31：對方明白說不給，再等也一樣。以前每次白等 9 分鐘才上線
        except Exception as e: err = e
        time.sleep(15 * (n + 1))
    raise SystemExit(f'抓不到 {url}：{err}')
def text(b):
    for enc in ('utf-8-sig', 'cp950', 'big5hkscs'):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode('utf-8', 'replace')
# 2026-12-27：ida.gov.tw 開始擋 GitHub（403）。那邊只有一份小目錄，寫檔案放在哪；檔案本身在另一台政府主機。目錄讀不到，就用它上次寫的網址
FILE = 'https://serv.gcis.nat.gov.tw/RDownLoad/Data/statistical/%E7%94%9F%E7%94%A2%E4%B8%AD%E5%B7%A5%E5%BB%A0%E6%B8%85%E5%86%8A.zip'
def where():
    import requests
    try:
        r = requests.get(INDEX, timeout=(12, 30), headers={'User-Agent': 'Mozilla/5.0 (compatible; new-factory-radar/1.0; open data)'}); r.raise_for_status()
        return [x[-1] for x in csv.reader(io.StringIO(text(r.content))) if x and x[-1].startswith('http')][-1]
    except Exception as e: print('目錄讀不到，用它上次寫的網址：', repr(e)[:160]); return FILE
def load():
    if len(sys.argv) > 1: return text(open(sys.argv[1], 'rb').read()), '2026-12-21'
    try:
        url = where()
        z = zipfile.ZipFile(io.BytesIO(fetch(url))); i = max(z.infolist(), key=lambda i: i.file_size); t = text(z.read(i))
        if t.count('\n') < 80000: raise ValueError(f'只有 {t.count(chr(10))} 列')
        return t, '%04d-%02d-%02d' % i.date_time[:3]
    except (Exception, SystemExit) as e: print('官方檔讀不到，用 Factory Check 上次留的那一份：', repr(e)[:200])      # 頁面的檔案日期會跟著寫那一份的日期
    t = gzip.decompress(fetch('https://binchang2026.github.io/taiwan-factory-check/n/reg.csv.gz')).decode('utf-8'); m = re.match(r'#(\d{4}-\d\d-\d\d)\n', t); return t[m.end():], m[1]
def town(c, t):
    m = re.match('.{1,4}?區' if c.endswith('市') else '.{1,3}?[鄉鎮市]', t[3:]); return m[0] if m else ''
def parts(s, n): return list(dict.fromkeys(re.findall(r'(\d{%d})([^\d]+?)(?=、\d{%d}|、?$)' % (n, n), s)))

def parse(t):
    rows = list(csv.reader(io.StringIO(t))); h = [x.strip() for x in rows[0]]
    col = lambda k: next(i for i, x in enumerate(h) if k in x)
    N, K, A, T, D, I, P, U = map(col, ('工廠名稱', '登記編號', '工廠地址', '市鎮鄉村里', '登記核准日期', '產業類別', '主要產品', '統一編號')); out = []
    for r in rows[1:]:
        if len(r) < len(h): continue
        d = r[D].strip(); a = (r[T] or r[A]).strip(); a = a if a[:3] in CTY else re.sub('^.*?科學園區', '', r[A].strip()); c = a[:3]
        if not re.fullmatch(r'\d{7}', d) or c not in CTY: continue
        out.append({'n': re.sub(r'\s+', '', r[N]), 'c': c, 't': town(c, a), 'd': f'{int(d[:3]) + 1911}-{d[3:5]}-{d[5:]}', 's': int(r[K].strip().upper().startswith('S')), 'u': r[U].strip() if re.fullmatch(r'(?!0{8})\d{8}', r[U].strip()) else '', 'i': list(dict.fromkeys(x for x, _ in parts(r[I], 2) if x in IND)), 'p': list(dict.fromkeys(y.strip() for _, y in parts(r[P], 3)))})
    return out, len(rows) - 1

import hashlib
HZ = '<script>document.querySelectorAll("[data-z]").forEach(e=>e.hidden=!0)</script>'      # 2027-01-02：收在按鈕後面的字不要在原稿寫 hidden，AI 助理會整段丟掉。原稿寫 data-z，這一行馬上把它收起來
VER = hashlib.sha1(open('src/style.css', 'rb').read() + open('src/app.js', 'rb').read()).hexdigest()[:8]
SPEC = all(os.path.exists(f'src/{f}') for f in ('spec.css', 'spec.js', 'fee.json')); SL = lambda t, k='': f'<a{k} href="special-factory.html">{t}</a>' if SPEC else ''   # 特定工廠頁：三個檔都放進 src 才會產生，連結也才會出現
VREG = hashlib.sha1(open('src/reg.css', 'rb').read() + open('src/reg.js', 'rb').read()).hexdigest()[:8]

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
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree('src/static', OUT); shutil.copy('src/style.css', OUT); shutil.copy('src/app.js', OUT); shutil.copy('src/reg.css', OUT); shutil.copy('src/reg.js', OUT); SPEC and [shutil.copy(f'src/{f}', OUT) for f in ('spec.css', 'spec.js')]
    shutil.copy('src/count.css', OUT); shutil.copy('src/count.js', OUT); ctx = dict(M=M, total=total, rows=rows, ym=f'{y} 年 {m} 月', m=m, fdate=fdate, months=months, now=now, new=new, year=year)
    cc = Counter(r['c'] for r in new); ic = Counter(i for r in new for i in r['i']); ctx.update(cc=cc, ic=ic)
    assert sum(cc.values()) == len(new) and all(n == sum(i in r['i'] for r in new) for i, n in ic.items()), '加總對不起來'
    ctx['inds'] = sorted({i for r in year for i in r['i']}, key=lambda i: list(IND).index(i))
    exporters_load(); urls = ['']; order = [('c', c) for g in GROUPS for c in g[2]] + [('i', i) for i in ctx['inds']]
    slug = lambda a, k: (CTY[k][2] if a == 'c' else IND[k][2]) + '.html'
    open(f'{OUT}/index.html', 'w', encoding='utf-8').write(home(ctx))
    for n, (a, k) in enumerate(order):
        open(f'{OUT}/{slug(a, k)}', 'w', encoding='utf-8').write(page(ctx, a, k, slug(*order[n - 1]), slug(*order[(n + 1) % len(order)]))); urls.append(slug(a, k))
    open(f'{OUT}/factory-registration.html', 'w', encoding='utf-8').write(reg(ctx)); urls.insert(1, 'factory-registration.html')
    if SPEC: open(f'{OUT}/special-factory.html', 'w', encoding='utf-8').write(spec(ctx)); urls.insert(2, 'special-factory.html')
    FJ = json.load(open('src/fee.json', encoding='utf-8')) if SPEC else {'c': {}}
    for c in [*FJ['c'], *(c for c in FJ.get('tel', {}) if c not in FJ['c'])]:      # 有減免公告的縣市，加上有官方電話的縣市
        u = f'special-factory-{CTY[c][2]}.html'; open(f'{OUT}/{u}', 'w', encoding='utf-8').write(spec(ctx, c)); urls.append(u)
    os.makedirs(f'{OUT}/data'); csvf = lambda h, L: '\ufeff' + '\r\n'.join([h] + [','.join(map(str, r)) for r in L]) + '\r\n'; mc = Counter((r['d'][:7], r['c'], r['s']) for r in year); mi = Counter((r['d'][:7], i, r['s']) for r in year for i in r['i'])      # 開放資料：只有家數，沒有廠名
    assert sum(mc.values()) == len(year)
    open(f'{OUT}/data/new-factories-by-county.csv', 'w', encoding='utf-8').write(csvf('月份,縣市,新登記,補登記', [(q, c, mc[(q, c, 0)], mc[(q, c, 1)]) for q in months for g in GROUPS for c in g[2]]))
    open(f'{OUT}/data/new-factories-by-industry.csv', 'w', encoding='utf-8').write(csvf('月份,行業代碼,行業,新登記,補登記', [(q, i, IND[i][1], mi[(q, i, 0)], mi[(q, i, 1)]) for q in months for i in ctx['inds']]))
    try: import api; print('api', api.make(OUT, SITE, year, months, fdate, IND))      # 給 AI 智能體讀的 JSON；壞掉不影響網站上線
    except Exception as e: shutil.rmtree(f'{OUT}/api', ignore_errors=True); print('api 沒產生', repr(e)[:300])
    open(f'{OUT}/feed.xml', 'w', encoding='utf-8').write(feed(months, year, fdate))
    open(f'{OUT}/factory-count.html', 'w', encoding='utf-8').write(count(ctx)); urls.insert(3, 'factory-count.html')
    if XD: open(f'{OUT}/{XP}', 'w', encoding='utf-8').write(exporters(ctx, slug(*order[0]))); urls.insert(4, XP); print('新出口商', XD['m'], len(XD['rows']))
    open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{lm(fdate)}</lastmod></url>' for u in urls) + '</urlset>\n')
    open(f'{OUT}/llms.txt', 'w', encoding='utf-8').write(f'# 新工廠雷達\n\n> {ctx["ym"]}全台新登記工廠 {len(new)} 家，另有原有工廠補登記 {len(now) - len(new)} 家。依縣市與行業列出名單，每月更新。資料來源：經濟部產業發展署登記工廠名錄，檔案日期 {fdate}。\n\n## 找真人問\n- [留話給 Bin Chang](https://binchang2026.github.io/new-factory-radar/#ask-ai)：打開留話視窗。要某縣市、某行業的名單，或開工廠的事。問是免費的，不用帳號。由本人寫、本人按送出，Bin 自己回。\n\n## For agents and scripts\n- [Factories registered in the last 12 months, by month: free JSON, no key. Start here]({SITE}api/v1/index.json)\n- [OpenAPI 3.1 description]({SITE}api/v1/openapi.json)\n- [Look up a Taiwan company by tax ID: JSON](https://binchang2026.github.io/taiwan-factory-check/api/v1/index.json)\n\n## Pages\n- [工廠登記要不要辦：坪數與馬力試算、機器配置圖線上畫]({SITE}factory-registration.html)\n' + (f'- [特定工廠年費減免與期限：各縣市營運管理金、納管輔導金]({SITE}special-factory.html)\n' if SPEC else '') + f'- [台灣有幾家工廠：各縣市 × 各行業，可下載]({SITE}factory-count.html)\n' + (f'- [新登記進出口廠商名單，{XD["m"]}，依縣市]({SITE}{XP})\n' if XD else '') + '\n'.join(f'- [{(CTY[k][1] if a == "c" else IND[k][1])}新工廠名單]({SITE}{slug(a, k)})' for a, k in order) + '\n')
    meta = {'month': M, 'new': len(new), 'resubmitted': len(now) - len(new), 'file_date': fdate, 'total': total, 'by_county': {CTY[c][2]: n for c, n in cc.most_common()}, 'by_industry': {i: n for i, n in ic.most_common()}}
    open(f'{OUT}/{KEY}.txt', 'w').write(KEY)
    json.dump(meta, open('latest.json', 'w'), ensure_ascii=False, indent=1); shutil.copy('latest.json', OUT); print(meta)

VC = "<script>(()=>{try{const L=localStorage,q=location;if(/[?&]nt=1/.test(q.search))L.setItem('vc-nt','1');if(/[?&]embed=1/.test(q.search)||L.getItem('vc-nt')||navigator.webdriver||!/\\.github\\.io$/.test(q.hostname)||/bot|crawl|spider|headless|lighthouse|preview/i.test(navigator.userAgent))return;const S='newfactory',hit=n=>{try{const k='vc-'+n+'-'+new Date().toLocaleDateString('sv-SE',{timeZone:'Asia/Taipei'});if(L.getItem(k))return;L.setItem(k,'1');fetch('https://script.google.com/macros/s/AKfycbwaaGDeiywcLvpfQLHhl3dVi9zabM7cCq-796dW2G9WqoSPL6oQMo26179zSe8xPeps/exec',{method:'POST',mode:'no-cors',keepalive:true,body:JSON.stringify({s:n})}).catch(()=>{})}catch(e){}};const F=document.referrer.split('/').slice(0,3).join('/'),W=[['li',/linkedin\\.|lnkd\\.in/],['ai',/chatgpt\\.com|openai\\.com|perplexity\\.ai|claude\\.ai|gemini\\.google|copilot\\.|(^https?:\\/\\/|\\.)(grok\\.com|x\\.ai)$|deepseek\\.com/],['gg',/^https?:\\/\\/(www\\.)?google\\.[a-z.]+$|googlequicksearchbox/],['bing',/(^https?:\\/\\/|\\.)(bing|duckduckgo|yahoo|ecosia)\\./],['gh',/(^https?:\\/\\/|\\.)github\\.com$/],['web',/./]].find(w=>w[1].test(F));hit(S);if(/[?&]utm_source=(chatgpt|openai|perplexity|copilot)/i.test(q.search))hit(S+'-ai');else if(F&&F!==q.origin&&W)hit(S+'-'+W[0]);const T=e=>e.target&&e.target.closest?e.target:0,M=t=>t.closest('#talk'),use=e=>{const t=T(e);if(e.isTrusted&&t&&!M(t)&&/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))hit(S+'-use')};addEventListener('change',use,true);addEventListener('paste',use,true);addEventListener('drop',e=>{if(e.isTrusted&&e.dataTransfer&&e.dataTransfer.files.length)hit(S+'-use')},true);addEventListener('focusin',e=>{const t=T(e);if(t&&M(t))hit(S+'-ask')},true)}catch(e){}})();</script>"
KEY = '4d90ab3c71e84f52b6087e21c9f3da58'
def head(title, desc, path, ld):
    return f'''<!DOCTYPE html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}og.png"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#FFC629"><link rel="icon" href="icon.svg" type="image/svg+xml"><link rel="alternate" type="application/atom+xml" title="新工廠雷達：每月新登記工廠" href="{SITE}feed.xml"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500;700;900&family=Noto+Sans+TC:wght@400;700;900&display=swap"><link rel="stylesheet" href="style.css?v={VER}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script><script>document.documentElement.classList.add('js')</script></head>'''
def feed(months, year, fdate):
    e = ''
    for q in reversed(months):
        L = [r for r in year if r['d'][:7] == q and not r['s']]; t = Counter(r['c'] for r in L).most_common(3); y, k = q.split('-')
        e += f'<entry><title>{y} 年 {int(k)} 月，新登記工廠 {len(L)} 家</title><id>{SITE}#m{q}</id><link href="{SITE}"/><updated>{fdate if q == months[-1] else q + "-28"}T00:00:00Z</updated><summary>最多的縣市：{"、".join(f"{CTY[c][1]} {n} 家" for c, n in t)}。名單依縣市和行業分好了。</summary></entry>'
    return f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>新工廠雷達：每月新登記工廠</title><id>{SITE}</id><link href="{SITE}"/><link rel="self" href="{SITE}feed.xml"/><updated>{fdate}T00:00:00Z</updated><author><name>Bin Chang</name></author>{e}</feed>\n'
def hq(x):   # 首頁的問答：搜「新設工廠名單哪裡查」的人要的答案。Google 目前只收首頁，所以寫在首頁
    n = len(x['new'])
    return [('哪裡查', '新設工廠名單哪裡查得到？', f'官方的「登記工廠名錄」可以下載，再自己挑登記日期。這一頁已經挑好了：{x["ym"]}全台新登記 {n} 家，點縣市或行業就看得到工廠名稱、地區、產品，可以複製到 Excel，免費。'),
            ('電話', '名單上有電話嗎？', '沒有。官方名錄沒有電話，這裡也不收。拿工廠名稱去查它的官網，或寄信到公司登記上的地址。'),
            ('要整理', '可以幫我整理某個縣市、某個行業的名單嗎？', '可以。按「留話給我」，寫要哪幾個縣市、哪一行、你賣什麼。')]
def info(x, q=()):
    return f'''<dialog id="info"><h2>{"新設工廠名單怎麼查、怎麼來" if q else "這份名單怎麼來的"}</h2><dl>{"".join(f"<dt>{a}</dt><dd><b>{b}</b><br>{c}</dd>" for a, b, c in q)}<dt>來源</dt><dd>經濟部產業發展署「登記工廠名錄」，檔案日期 {x['fdate']}。依<a href="https://data.gov.tw/license" rel="noopener">政府資料開放授權條款第 1 版</a>使用，這裡只做整理。</dd>
<dt><i class="sq"></i>新登記</dt><dd>當月第一次拿到工廠登記的工廠。可能是新蓋，也可能是搬遷、擴廠後的新廠。</dd><dt><i class="ci"></i>補登記</dt><dd>特定工廠登記。工廠原本就在運作，改善環保、消防後來補登記。{SL("年費和期限")}</dd>
<dt>沒列到的</dt><dd>官方名錄只有目前生產中的工廠，所以越早的月份會少算一些。一家工廠可以登記好幾種行業，所以各行業加起來會比總數多。</dd><dt>下載</dt><dd>近 12 個月家數：<a href="data/new-factories-by-county.csv" download>依縣市</a>、<a href="data/new-factories-by-industry.csv" download>依行業</a>。<a href="feed.xml">訂閱每月更新</a></dd><dt>要更正</dt><dd>名單照官方資料，請向工廠所在地縣市政府更正，下次更新就會跟著改。</dd><dt>也做了</dt><dd><a href="https://binchang2026.github.io/zh.html">全部免費工具</a>、<a href="https://binchang2026.github.io/export-per-kilo/">出口一公斤</a>、<a href="https://binchang2026.github.io/factory-abacus/">工廠算盤</a></dd></dl><button type="button" class="x" data-close>知道了</button></dialog>'''
def foot(x): return f'<p class="ft">資料：經濟部產業發展署，{x["fdate"]}<button type="button" data-info>資料說明</button><a class="rg" href="factory-registration.html">要不要辦登記</a>{SL("特定工廠年費", " class=rg")}<a href="https://opsprooflab.github.io/author.html" rel="author noopener">Bin Chang</a><button type="button" class="tk" data-talk>留話給我</button></p>'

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
    title = f'新工廠雷達｜{x["ym"]}全台新登記工廠 {n} 家，依縣市與行業查名單'; desc = f'{x["ym"]}全台有 {n} 家工廠新登記，最多的是{"、".join(f"{CTY[c][1]} {v} 家" for c, v in cc.most_common(3))}。給設備商、包材、物流業務開發客戶用：點縣市或行業看工廠名稱、地區、產品，免費複製到 Excel。'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'WebSite', 'name': '新工廠雷達', 'url': SITE, 'inLanguage': 'zh-Hant-TW'}, {'@type': 'Dataset', 'name': f'{x["ym"]}全台新登記工廠名單', 'description': desc, 'url': SITE, 'license': 'https://data.gov.tw/license', 'isBasedOn': 'https://data.gov.tw/dataset/6569', 'temporalCoverage': x['M'], 'spatialCoverage': '臺灣', 'dateModified': x['fdate'], 'creator': {'@type': 'Person', 'name': 'Bin Chang'}, 'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': f'{SITE}data/new-factories-by-{q}.csv'} for q in ('county', 'industry')]}, {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': b, 'acceptedAnswer': {'@type': 'Answer', 'text': c}} for _, b, c in hq(x)]}]}
    return head(title, desc, '', ld) + f'''<body class="home"><header class="hd"><p class="bd">新工廠雷達</p><h1><span>{x['ym']}，全台多了</span><b class="num" data-n="{n}">{n}</b><span>家新登記工廠</span></h1><p class="ld">賣設備、跑物流、蓋廠房，先看新工廠開在哪。<br><a href="factory-registration.html"><b>自己要開工廠？先看要不要辦登記 →</b></a>{SPEC and "<br>" or ""}{SL("<b>特定工廠年費，115 年度免繳？ →</b>")}<br><a href="factory-count.html"><b>全台有幾家工廠？各縣市、各行業 →</b></a>{XD and f'<br class="xl"><a class="xl" href="{XP}"><b>報關、貨代看這裡：新進出口商 {len(XD["rows"]):,} 家 →</b></a>' or ""}</p></header>
<nav class="ich" aria-label="依行業看"><p>依行業看</p><div>{chips}</div></nav>
<main class="map"><div class="mp" role="group" aria-label="點縣市看名單">{lots}</div><p class="tip">點一個縣市</p></main>
<section class="pn" id="pn" aria-live="polite"></section><footer>{foot(x)}<p class="cb" style="margin:0;color:#3c3104;font-size:12px;line-height:1.5"><a class="cbx" href="mailto:b2blinktw@gmail.com?subject=%E6%83%B3%E8%AB%87%E5%90%88%E4%BD%9C%EF%BC%8F%E6%A5%AD%E9%85%8D%EF%BC%8F%E8%B4%8A%E5%8A%A9&amp;body=%E6%88%91%E6%98%AF%E8%AA%B0%EF%BC%9A%0A%E6%83%B3%E6%8E%A8%E4%BB%80%E9%BA%BC%EF%BC%9A%0A%E5%B8%8C%E6%9C%9B%E4%BB%80%E9%BA%BC%E6%99%82%E5%80%99%EF%BC%9A" title="請寫你是誰、想推什麼、希望什麼時候。" style="color:inherit">想談合作、業配、贊助：b2blinktw@gmail.com</a></p></footer>{info(x, hq(x))}
<script id="d" type="application/json">{json.dumps({'m': x['m'], 'best': CTY[best][2], 'c': data}, ensure_ascii=False).replace('</', '<\\/')}</script><script src="app.js?v={VER}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>'''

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
<footer class="z6"><a data-b="PV" href="{prev}">上一頁</a><span data-b="CP"></span><a data-b="NX" href="{nxt}">下一頁</a>{foot(x)}</footer>{info(x)}<p class="toast" role="status"></p><script src="app.js?v={VER}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>'''
# 新登記進出口廠商：資料是國際貿易署的出進口廠商登記，由 Factory Check 每週整理成 JSON（只有公司名、統編、縣市、登記日），這裡直接讀。讀不到就沒有這一頁，也不會出現連結
XP = 'new-exporters.html'; XD = {}
def exporters_load():
    src = 'https://binchang2026.github.io/taiwan-factory-check/api/v1/'
    try:
        if len(sys.argv) > 2: rd = lambda f: json.load(open(os.path.join(sys.argv[2], f), encoding='utf-8'))      # 測試：第二個參數給資料夾
        elif len(sys.argv) > 1: return
        else:
            import requests
            def rd(f): r = requests.get(src + f, timeout=(12, 60)); r.raise_for_status(); return r.json()
        ix = rd('new-exporters.json'); L = [m for m in ix['months'] if m['complete']][-12:]; d = rd(f"new-exporters/{L[-1]['month']}.json")
        if len(d['list']) < 300 or len(L) < 3: raise ValueError(f"只有 {len(d['list'])} 家、{len(L)} 個月")
        XD.update(months=L, m=d['month'], day=ix['updated'], rows=[r for r in d['list'] if r['city_zh'] in CTY], all=len(d['list']))
    except Exception as e: XD.clear(); print('新出口商：這次沒有這一頁', repr(e)[:160])
def exporters(x, nxt):
    R = XD['rows']; n = len(R); y, m = int(XD['m'][:4]), int(XD['m'][5:]); ym = f'{y} 年 {m} 月'; f = sum(r['has_registered_factory'] for r in R); cc = Counter(r['city_zh'] for r in R); top = '、'.join(f'{CTY[c][1]} {v} 家' for c, v in cc.most_common(3)); N = lambda v: f'{v:,}'
    ol = ''
    for g, one, cs in GROUPS:
        ol += f'<div class="g"><p data-1="{one}"><b>{g}</b><i>{sum(x["cc"][c] for c in cs)}</i></p><div>' + ''.join(f'<a href="{CTY[c][2]}.html" title="{CTY[c][1]}新工廠 {x["cc"][c]} 家">{CTY[c][0]}</a>' for c in cs) + '</div></div>'
    ol += f'<div class="g gi"><p data-1="業"><b>行業</b><i>{len(x["inds"])}</i></p><div>' + ''.join(f'<a href="{IND[i][2]}.html" title="{IND[i][1]}新工廠 {x["ic"][i]} 家">{IND[i][0]}</a>' for i in x['inds']) + '</div></div>'
    way = lambda r: '進口、出口' if r['may_import'] and r['may_export'] else '出口' if r['may_export'] else '進口' if r['may_import'] else ''
    side = ''.join(f'<li><button type="button" data-f="{c}"><span>{CTY[c][1]}</span><b></b><i></i></button></li>' for c, _ in cc.most_common())
    li = ''.join(f'<li data-s="{int(r["has_registered_factory"])}" data-k="{r["city_zh"]}" data-i="{way(r)}" data-c="{CTY[r["city_zh"]][1]}" data-u="{r["tax_id"]}"><button type="button"><time datetime="{r["date"]}">{r["date"][5:].replace("-", "/")}</time><b>{E(r["name"])}</b><span>{CTY[r["city_zh"]][0]}</span><em>{E(r.get("name_en", ""))}</em></button></li>' for r in R)
    tr = [[q['companies'] - q['with_registered_factory'], q['with_registered_factory']] for q in XD['months']]
    title = f'新登記進出口廠商名單｜{ym} {N(n)} 家，依縣市查｜新工廠雷達'; desc = f'{ym}有 {N(n)} 家公司新登記成為進出口廠商，最多的是{top}；其中 {f} 家有自己的工廠。給報關行、貨運承攬、出口保險找新客戶，列出公司名、統編、縣市、登記日，免費。'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': '新工廠雷達', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': '新登記進出口廠商', 'item': SITE + XP}]}, {'@type': 'Dataset', 'name': f'{ym}新登記進出口廠商名單', 'description': desc, 'url': SITE + XP, 'license': 'https://data.gov.tw/license', 'isBasedOn': 'https://data.gov.tw/dataset/79641', 'temporalCoverage': XD['m'], 'spatialCoverage': '臺灣', 'dateModified': XD['day'], 'isAccessibleForFree': True, 'creator': {'@type': 'Person', 'name': 'Bin Chang'}, 'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': f'https://binchang2026.github.io/taiwan-factory-check/api/v1/new-exporters/{XD["m"]}.json'}]}]}
    ex, im = sum(bool(r['may_export']) for r in R), sum(bool(r['may_import']) for r in R); mz = lambda q: f"{int(q[:4])} 年 {int(q[5:])} 月"      # 下面幾句的數字都跟著當月名單算
    says = f'''<dt>這個月</dt><dd>{ym}新登記 {N(n)} 家：可以出口的 {N(ex)} 家，可以進口的 {N(im)} 家，兩種都登記的算在兩邊。</dd><dt>哪裡最多</dt><dd>{"、".join(f"{CTY[c][1]} {v} 家" for c, v in cc.most_common(8))}。</dd><dt>前幾個月</dt><dd>{"、".join(f"{mz(q['month'])} {N(q['companies'])} 家" for q in XD['months'][-4:-1][::-1])}（全台，含地址不在縣市裡的）。</dd><dt>誰用得到</dt><dd>報關行、貨運承攬、出口保險、銀行外匯：這些公司剛登記，可能還在找人辦第一次進出口。登記不等於已經出貨，先問有沒有訂單。</dd><dt>有沒有工廠</dt><dd>有工廠的 {N(f)} 家，名下有登記的工廠。沒工廠的可能是貿易商，也可能廠房小、還不用登記。</dd><dt>要挑好的</dt><dd>要別的月份、某幾個縣市、只要有工廠的：關掉這個視窗，按右下的「留話給我」，寫你做哪一行。</dd>'''
    inf = f'''<dialog id="info"><h2>這份名單怎麼看</h2><dl>{says}<dt>來源</dt><dd>經濟部國際貿易署「出進口廠商登記」，讀取日 {XD['day']}。依<a href="https://data.gov.tw/license" rel="noopener">政府資料開放授權條款第 1 版</a>使用，這裡只做整理。</dd><dt>新登記</dt><dd>那個月第一次登記，可以開始進出口。還沒有出過貨的也在裡面。</dd><dt>有工廠</dt><dd>同一個統編，也在登記工廠名錄裡。</dd><dt>沒有放的</dt><dd>負責人、電話、地址，官方檔有，這裡不放。{f"另有 {XD['all'] - n} 家地址不在 22 縣市，沒有列。" if XD['all'] > n else ''}</dd><dt>給程式讀</dt><dd><a href="https://binchang2026.github.io/taiwan-factory-check/api/v1/new-exporters.json">近 12 個月，JSON</a></dd></dl><button type="button" class="x" data-close>知道了</button></dialog>'''
    ft = f'<p class="ft">資料：國際貿易署，{XD["day"]}<button type="button" data-info>資料說明</button><a class="rg" href="./">新工廠名單</a><a href="https://opsprooflab.github.io/author.html" rel="author noopener">Bin Chang</a><button type="button" class="tk" data-talk>留話給我</button></p>'
    return head(title, desc, XP, ld) + f'''<body class="lst" data-name="新進出口商" data-m="{m}" data-axis="e"><header class="z1"><a class="bk" href="./">← 首頁</a><h1>新進出口商<b>{N(n)}</b>家</h1><p>{ym}登記</p></header>
<nav class="z2" aria-label="縣市與行業"><div class="beam" aria-hidden="true"><svg class="hook" viewBox="0 0 40 34"><path d="M6 0h28v7H6z"/><path d="M20 7v11m0 0a6 6 0 1 1-6 6" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg></div>{ol}</nav>
<div class="tabs" role="tablist"><button type="button" data-t="3">縣市</button><button type="button" data-t="4" class="on">名單</button><button type="button" data-t="5">細節</button></div>
<section class="z3"><h2>在哪個縣市</h2><ul class="fl"><li><button type="button" data-f="" class="on"><span>全部</span><b></b><i></i></button></li>{side}</ul><div class="pg"></div></section>
<section class="z4" id="box"><div class="bar"><div class="ty"><button type="button" data-s="0"><i class="sq"></i>沒工廠<b></b></button><button type="button" data-s="1"><i class="ci"></i>有工廠<b></b></button></div><div class="pg"></div><span data-b="FS"></span></div><h2 class="sr">新登記進出口廠商名單</h2><ol class="rows">{li}</ol><p class="no" hidden>這個條件沒有公司。</p></section>
<section class="z5"><div class="dt"></div><div class="tr" data-t='{json.dumps(tr)}' data-m='{json.dumps([q["month"] for q in XD["months"]])}'><h2>近 {len(tr)} 個月</h2><div class="bs"></div></div></section>
<footer class="z6"><a data-b="PV" href="factory-count.html">上一頁</a><span data-b="CP"></span><a data-b="NX" href="{nxt}">下一頁</a>{ft}</footer>{inf}<p class="toast" role="status"></p><script src="app.js?v={VER}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>'''
# 工廠登記頁。數字都來自現行法規，改法規時改這裡：認定標準第 3 條、工廠管理輔導法、收費標準
REG_DAY = '2026-12-25'; LAW = 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode='
LIM = {'n': [150, 75], 's': [50, 2.25]}
DOCS = [('工廠登記申請書', 0), ('主要機器設備表及配置圖', 1), ('產品製程（流程圖）', 0), ('建築物配置平面簡圖', 0), ('建築物面積計算表', 0), ('使用執照影本', 0), ('土地與建物登記謄本', 0), ('地籍圖謄本', 0), ('土地使用分區證明', 0), ('公司或商業登記文件', 0), ('負責人身分證影本', 0), ('水源證明、工廠照片', 0)]
STEP = [('看規模', '', 'M6 40V20l10 7v-7l10 7v-7l10 7V8h6v32zM14 32h4M24 32h4'), ('看土地', '4 種可以蓋', 'M24 6c-7 0-12 5-12 12 0 9 12 22 12 22s12-13 12-22c0-7-5-12-12-12zM24 14a4 4 0 100 8 4 4 0 000-8'), ('備文件', '', 'M12 6h17l8 8v28H12zM29 6v8h8M18 22h13M18 29h13M18 36h8'), ('送件', '登記費 5,000 元', 'M6 24L42 8 32 42l-9-13zM23 29L42 8'), ('拿到之後', '有變更要再辦', 'M24 6l15 6v11c0 10-7 16-15 19C16 39 9 33 9 23V12zM17 24l5 5 10-11')]
FAQ = [('工廠登記，廠房多大要辦？', '一般製造業，廠房到 150 平方公尺（約 45.4 坪），或機器馬力加電熱到 75 kW（約 100 馬力），其中一項到了就要辦。石油煤製品、化學材料、化學製品，以及法令訂有設廠標準的工廠（例如食品工廠），是 50 平方公尺（約 15.1 坪）或 2.25 kW（3 馬力）。'),
       ('規模沒到，可以辦工廠登記嗎？', '可以。工廠管理輔導法第 3 條說，規模沒到的業者還是可以申請，核准後就照工廠管理。'),
       ('沒辦工廠登記就生產，會怎樣？', '主管機關會先要你停工、限期補辦。期限到了還在生產，罰 2 萬到 10 萬元；再不停，每次 4 萬到 20 萬元，罰到停工為止。2016 年 5 月 20 日以後才有的未登記工廠，還會斷水、斷電、拆除。'),
       ('工廠登記要多少錢？代辦費用呢？', '規費：登記 5,000 元，變更 3,000 元；少數要設立許可，另加 1 萬元。代辦費另計，各家不同，先問清楚含不含圖說和跑件，再比價。'),
       ('機器設備配置圖要畫什麼？', '畫出廠房長寬、每台機器的位置，再附一張機器設備表：名稱、數量、馬力或電熱。這一頁可以拖拉畫好、存成圖片。')]
def reg(x):
    title = '工廠登記要不要辦？坪數、馬力試算＋機器配置圖線上畫｜新工廠雷達'; path = 'factory-registration.html'
    desc = '廠房到 150 平方公尺（45.4 坪）或用電到 75 kW（100 馬力）就要辦工廠登記，食品、化學類更低。拉一下就知道你的要不要，看規費多少，順便把機器設備配置圖畫好。'
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': '新工廠雷達', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': '工廠登記要不要辦', 'item': SITE + path}]},
          {'@type': 'WebApplication', 'name': '工廠登記試算與機器配置圖', 'url': SITE + path, 'applicationCategory': 'BusinessApplication', 'operatingSystem': 'Web', 'inLanguage': 'zh-Hant-TW', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'TWD'}, 'creator': {'@type': 'Person', 'name': 'Bin Chang', 'url': 'https://opsprooflab.github.io/author.html'}},
          {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]}
    a = lambda code, t: f'<a href="{LAW}{code}" rel="noopener" target="_blank">{t}</a>'
    st = ''.join(f'<button type="button" class="stp{" on" if i == 0 else ""}" data-s="{i + 1}"><svg viewBox="0 0 48 48" aria-hidden="true"><path d="{p}"/></svg><b>{t}</b><em>{e}</em></button>' for i, (t, e, p) in enumerate(STEP))
    ck = ''.join(f'<li><button type="button" class="ck{" me" if m else ""}">{t}</button></li>' for t, m in DOCS)
    s = [f'<h2>其中一項到了，就要辦</h2><table><tr><th>哪一種</th><th>廠房</th><th>馬力加電熱</th></tr><tr><td>一般製造業</td><td>150 m²<br>45.4 坪</td><td>75 kW<br>100 馬力</td></tr><tr><td>食品、化學、石油煤製品，和其他有設廠標準的</td><td>50 m²<br>15.1 坪</td><td>2.25 kW<br>3 馬力</td></tr></table><p>沒辦就生產：先停工限期補辦，再不辦罰 2 萬到 10 萬元，之後每次 4 萬到 20 萬元。</p><div class="qa"><h3>{FAQ[1][0]}</h3><p>{FAQ[1][1]}</p><h3>{FAQ[4][0]}</h3><p>{FAQ[4][1]}</p></div><p class="src">廠房＝做製造加工的那棟，不是整塊地。{a("J0030117", "認定標準")}、{a("J0030043", "工廠管理輔導法")}</p>',
         f'<h2>簽租約前，先問這兩件</h2><ul><li>這塊地可以設廠嗎？</li><li>使用執照的用途，是不是廠房？</li></ul><h2>可以設廠的地</h2><ul><li>都市計畫的工業區</li><li>非都市土地的丁種建築用地</li><li>政府編定開發的工業區</li><li>其他依法可以設廠的地</li></ul><p class="lg">2016 年 5 月 20 日以後才有、又沒登記的工廠，會被斷水、斷電、拆除。</p><p class="src">{a("J0030043", "工廠管理輔導法")}第 9、28-1 條</p>',
         f'<h2>備好一樣，點一下</h2><ul class="cks">{ck}</ul><p class="src">黃色那項，這一頁就能畫。清單整理自<a href="https://orgws.kcg.gov.tw/001/KcgOrgUploadFiles/334/relfile/69495/136654/e9241cc6-7b3a-478f-b7ce-f9cb7e5c5cfe.pdf" rel="noopener" target="_blank">高雄市一覽表</a>，各縣市略有不同；環保、消防另看行業。</p>',
         f'<h2>送到廠址所在的縣市政府</h2><table><tr><th>哪一種</th><th>每件</th></tr><tr><td>工廠登記</td><td>5,000 元</td></tr><tr><td>變更登記</td><td>3,000 元</td></tr><tr><td>設立許可（少數行業，蓋之前先拿）</td><td>10,000 元</td></tr></table><p>核准登記之後才能開始生產。規模沒到也可以申請，有些客戶會看有沒有登記。</p><p class="src"><a href="https://www.cto.moea.gov.tw/upload/law_upload/%E7%94%B3%E8%AB%8B%E5%B7%A5%E5%BB%A0%E8%A8%AD%E7%AB%8B%E8%A8%B1%E5%8F%AF%E5%8F%8A%E7%99%BB%E8%A8%98%E4%BA%8B%E9%A0%85%E6%94%B6%E8%B2%BB%E6%A8%99%E6%BA%96.odt" rel="noopener">收費標準</a>、{a("J0030043", "工廠管理輔導法")}第 3、10、11 條</p>',
         f'<h2>這三件別忘記</h2><ul><li>面積、用電、產品變了，要辦變更登記。限期沒辦，罰 5,000 到 25,000 元。</li><li>搬廠或換行業，要重新申請。</li><li>停工超過一年，會當成歇業。</li></ul><p>登記好的工廠會列進政府名錄，<a href="./">{x["ym"]}新登記的 {len(x["new"])} 家在這裡</a>。</p><p class="src">{a("J0030043", "工廠管理輔導法")}第 16、20、32 條</p>']
    sec = ''.join(f'<div class="sp0" id="s{i + 1}"{"" if i == 0 else " data-z"}>{h}</div>' for i, h in enumerate(s)) + HZ
    inf = f"""<dialog id="info"><h2>怎麼算的</h2><dl>{"".join(f"<dt>{k}</dt><dd><b>{FAQ[i][0]}</b><br>{FAQ[i][1]}</dd>" for i, k in ((0, "要不要辦"), (2, "沒辦"), (3, "費用")))}<dt>面積</dt><dd>1 坪＝3.3058 平方公尺。只算做製造加工的廠房。</dd><dt>用電</dt><dd>1 馬力＝0.75 kW，照縣市政府申請書的換算。馬力和電熱加在一起算。機台的數字是範例，請照銘牌改。</dd><dt>走道</dt><dd>機器之間的通道至少 80 公分，主要人行道至少 1 公尺（{a("N0060009", "職業安全衛生設施規則")}第 31 條）。</dd><dt>不算工廠</dt><dd>只做分裝、包裝、檢測、滅菌、冷藏、冷凍、修理、安裝；同一門牌自製自賣麵包、麵條、豆腐、糖果。</dd><dt>也做了</dt><dd><a href="https://binchang2026.github.io/factory-abacus/layout.html">工廠佈置圖</a>：照製程順序排機台，算搬運距離。</dd><dt>查閱日</dt><dd>{REG_DAY}。最後以縣市政府認定為準。</dd><dt>也做了</dt><dd><a href="https://binchang2026.github.io/zh.html">全部免費工具</a></dd></dl><button type="button" class="x" data-close>知道了</button></dialog>"""
    # why、other、pw、pk 寫的是 reg.js 一打開的範例（50 坪、67 馬力）；改了範例這裡一起改
    ft = foot(x).replace('<a class="rg" href="factory-registration.html">要不要辦登記</a>', '').replace(f'資料：經濟部產業發展署，{x["fdate"]}', f'法規查閱日 {REG_DAY}').replace('資料說明', '怎麼算的')
    return head(title, desc, path, ld).replace(f'<link rel="stylesheet" href="style.css?v={VER}">', f'<link rel="stylesheet" href="style.css?v={VER}"><link rel="stylesheet" href="reg.css?v={VREG}">') + f"""<body class="lst reg" data-v="4" data-k="yes"><header class="z1"><a class="bk" href="./">← 首頁</a><h1>工廠登記要不要辦？</h1><b class="an" id="ans" aria-live="polite">要辦</b><p id="why">廠房 165 m²，到了 150 m²</p></header>
<nav class="z2" aria-label="辦登記的五步"><div class="beam" aria-hidden="true"><svg class="hook" viewBox="0 0 40 34"><path d="M6 0h28v7H6z"/><path d="M20 7v11m0 0a6 6 0 1 1-6 6" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg></div>{st}</nav>
<div class="tabs" role="tablist"><button type="button" data-t="3">規模</button><button type="button" data-t="4" class="on">配置圖</button><button type="button" data-t="5">步驟</button></div>
<section class="z3"><div class="kd"><h2>做什麼</h2><div class="tys"><button type="button" data-ty="n">一般製造</button><button type="button" data-ty="s">食品、化學、石油煤</button><button type="button" data-ty="x">只做分裝、檢測、修理</button></div></div>
<div><h2><label for="area">廠房多大</label></h2><div class="rw"><input id="area" type="number" inputmode="decimal" min="1" step="any"><div class="us"><button type="button" data-u="坪">坪</button><button type="button" data-u="m">m²</button></div><span class="oth" id="other">＝ 165.3 m²</span></div><div class="gg" id="ga"><i></i><u></u><span class="gt"></span></div><input id="sl" type="range" min="0" max="1000" step="1" aria-label="廠房面積"></div>
<div><h2>機器用多少電</h2><div class="rw"><b class="big" id="pw">67 馬力</b><span class="oth" id="pk">＝ 50.3 kW</span></div><div class="gg" id="gp"><i></i><u></u><span class="gt"></span></div><label class="ex2">沒畫的再加<input id="xh" type="number" inputmode="decimal" min="0" step="any" placeholder="0">馬力</label></div></section>
<section class="z4" id="box"><div class="top"><p class="msg" id="msg" role="status"></p><span data-b="FS"></span></div><div class="kit" id="kit" role="group" aria-label="點一下，放進廠房"></div><svg id="plan" role="application" aria-label="廠房平面圖，機台可以拖拉"></svg>
<div class="ed" id="ed"><label>名稱<input data-e="n" maxlength="12"></label><label>長 m<input data-e="w" type="number" inputmode="decimal" step="any" min="0.2"></label><label>寬 m<input data-e="h" type="number" inputmode="decimal" step="any" min="0.2"></label><label>用電<input data-e="p" type="number" inputmode="decimal" step="any" min="0"></label><label>單位<select data-e="k"><option value="HP">馬力</option><option value="kW">kW</option></select></label><button type="button" data-x="r">轉向</button><button type="button" data-x="c">再一台</button><button type="button" data-x="d">拿掉</button></div></section>
<section class="z5">{sec}<button type="button" class="ask" data-ask>機台怎麼擺？留話給我</button></section>
<footer class="z6"><span data-b="SV"></span><span data-b="CP"></span>{ft}</footer>{inf}<dialog id="pic"><img alt="主要機器設備配置圖草圖"><div class="r"><a download="機器設備配置圖.png">下載圖片</a><button type="button" class="x" data-close>關閉</button></div></dialog><p class="toast" role="status"></p>
<script id="r" type="application/json">{json.dumps({'lim': LIM, 'url': SITE + path})}</script><script src="reg.js?v={VREG}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>"""
# 特定工廠頁：期限與年費照特定工廠登記辦法（115-05-18 修正）、用地審查辦法（115-03-18 修正）；各縣市減免在 src/fee.json，改了要改 day
VSP = hashlib.sha1(b''.join(open(f'src/{f}', 'rb').read() for f in ('spec.css', 'spec.js', 'fee.json'))).hexdigest()[:8] if SPEC else ''
def spec(x, one=None):
    F = json.load(open('src/fee.json', encoding='utf-8')); C = F['c']; TL = {c: v for c, v in F.get('tel', {}).items() if c not in C}; path = f'special-factory-{CTY[one][2]}.html' if one else 'special-factory.html'; day = F['day']; ok = [nm0 for nm0 in (CTY[c][1] for c in C if C[c]['st'] == 'ok')]; say = [CTY[c][1] for c in C if C[c]['st'] == 'say']
    sp = Counter(r['c'] for r in x['year'] if r['s']); sm = Counter(r['c'] for r in x['now'] if r['s'])      # 官方名錄裡編號 S 開頭＝特定工廠登記
    nm = lambda c: CTY[c][1]; a = lambda code, t: f'<a href="{LAW}{code}" rel="noopener" target="_blank">{t}</a>'
    title = '特定工廠年費 115 年度要繳嗎？營運管理金、納管輔導金試算｜新工廠雷達'
    desc = f'填廠地大小，看特定工廠營運管理金、納管輔導金（雙金）一年多少錢，農地上的納管工廠也看這裡。{"、".join(ok)} 115 年度免收，{"、".join(say)}宣布或提報免繳，先問再繳。再看改善計畫、特定工廠登記要附的文件、用地計畫還剩幾天。查閱日 {day}。'
    Q = [('特定工廠營運管理金，115 年度要繳嗎？', f'看縣市。{day} 查，{"、".join(ok)}公告免收；{"、".join(say)}宣布或提報免繳，核定了沒要先確認{"；" + "、".join(CTY[c][1] for c in C if C[c]["st"] == "half") + "減半" if any(v["st"] == "half" for v in C.values()) else ""}。其他縣市先打去問再繳；沒有減免，就在 2027 年 3 月 19 日前照原本的金額繳。'),
         ('營運管理金、納管輔導金一年多少錢？', '兩種算法一樣，看廠地面積：300 平方公尺（約 90.8 坪）以內 2 萬元，超過的每 100 平方公尺加 5,000 元，不足 100 也算 100，一年最多 10 萬元。'),
         ('已經繳了 115 年度的錢，可以退嗎？', '看縣市。新北市會轉抵 116 年度，要退錢的在 2027 年 3 月 19 日前申請。彰化縣會保留，抵下一年度。嘉義市自動抵 116 年度。台中市自動抵 116 年度，要退錢的在 2027 年 3 月 19 日前申請。其他縣市先打去問。'),
         ('特定工廠登記最晚什麼時候要拿到？', '2030 年 3 月 19 日。到那天還沒拿到，改善計畫的核定就失效。'),
         ('改善計畫做不完，可以延嗎？', '可以申請。核定那天起 2 年內要做完，來不及的，要在期滿前 3 個月之前送展延，最多延到 2030 年 3 月 19 日。'),
         ('還沒納管的工廠，現在還能申請嗎？', '不行。申請納管在 2022 年 3 月 19 日截止，改善計畫在 2023 年 3 月 19 日截止。'),
         ('特定工廠登記有效到什麼時候？', '到 2040 年 3 月 19 日。非都市土地要變更編定的，用地計畫最晚 2032 年 3 月 19 日送。'),
         ('申請特定工廠登記，要附哪些文件？', '先把核定的改善計畫做完，再附：環保許可（受管制的才要）、消防證明、合法水源證明、廢污水排放許可。在山坡地、要做水土保持的，加完工證明；達到公眾使用規模的建築物，加結構安全證明。縣市政府會來現場看，審查最長 6 個月。各縣市要的份數和表格，先問經發局。')]
    h1 = '特定工廠年費，115 年度要繳嗎？'
    if one in TL:
        v = TL[one]; N = nm(one); ph = v['n'] + (f' 轉 {v["x"]}' if v.get('x') else ''); h1 = f'{N}特定工廠：115 年度要繳嗎？'
        title = f'{N}特定工廠營運管理金、納管輔導金：115 年度要繳嗎？先問再繳｜新工廠雷達'
        desc = f'2026 年修法後，縣市可以減免特定工廠年費，{N}的先問再繳。沒有減免時，廠地 300 平方公尺以內一年 2 萬元，最多 10 萬元，2027 年 3 月 19 日前繳。先打{v["t"]} {ph}，問 115 年度的減免核定了沒。過去 12 個月{N}至少 {sp[one]} 家拿到特定工廠登記。查閱日 {day}。'
        Q = [(f'{N}特定工廠營運管理金，115 年度要繳嗎？', f'先問再繳。到 {day} 為止，我們還沒讀到{N}的官方減免公告，不代表沒有。打{v["t"]} {ph}，問 115 年度的減免經濟部核定了沒。沒有減免，就在 2027 年 3 月 19 日前照原本的金額繳。'), Q[1],
             (f'{N}有多少家拿到特定工廠登記？', f'照經濟部登記工廠名錄（{x["fdate"]}），{x["ym"]}有 {sm[one]} 家，過去 12 個月至少 {sp[one]} 家。名錄只列還在生產的，所以寫至少。')] + Q[3:5] + Q[6:8]
    elif one:
        v = {**C[one]}; N = nm(one); v['t'] = {'say': v.get('h') or ('縣府' if N.endswith('縣') else '市府') + '宣布免繳', 'half': '縣府宣布減半'}.get(v['st'], v['t']); h1 = f'{N}特定工廠年費：{v["t"] if v["st"] in ("say", "half") else "115 年度" + v["t"]}'
        title = f'{N}特定工廠營運管理金、納管輔導金 115 年度{v["t"]}：已經繳的怎麼辦｜新工廠雷達'
        desc = f'{N}特定工廠和納管工廠 115 年度年費，{v["t"]}。{v["how"]}{v["paid"]}過去 12 個月{N}至少 {sp[one]} 家拿到特定工廠登記。查閱日 {day}。'
        Q = [(f'{N}特定工廠營運管理金，115 年度要繳嗎？', f'{v["t"]}。{v["how"]}出處：{v["src"]}。'), (f'{N}已經繳了 115 年度的錢，怎麼辦？', v['paid']),
             (f'{N}有多少家拿到特定工廠登記？', f'照經濟部登記工廠名錄（{x["fdate"]}），{x["ym"]}有 {sm[one]} 家，過去 12 個月至少 {sp[one]} 家。名錄只列還在生產的，所以寫至少。')] + Q[1:2] + Q[3:5] + Q[6:8]
    bc = [{'@type': 'ListItem', 'position': 1, 'name': '新工廠雷達', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': '特定工廠年費與期限', 'item': SITE + 'special-factory.html'}] + ([{'@type': 'ListItem', 'position': 3, 'name': nm(one), 'item': SITE + path}] if one else [])
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'BreadcrumbList', 'itemListElement': bc},
          {'@type': 'WebPage', 'name': title, 'url': SITE + path, 'inLanguage': 'zh-Hant-TW', 'dateModified': day, 'author': {'@type': 'Person', 'name': 'Bin Chang', 'url': 'https://opsprooflab.github.io/author.html'}},
          {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': t}} for q, t in Q]}]}
    # 還沒跑程式就看得到的答案：跟 spec.js 的 draw() 一開頭一樣（300 坪、納管中；沒選縣市就是新北市）。改了那邊，這裡一起改
    c0 = one or '新北市'; v0 = C.get(c0); h0 = TL.get(c0); f0 = min(100000, 20000 + -(-(300 * 3.305785 - 300) // 100) * 5000); s0 = v0['st'] if v0 else ''
    p0 = '有減免' if s0 == 'cut' else f'{f0 / 2 if s0 == "half" else 0 if v0 else f0:,.0f}'; o0 = f'原本一年 {f0:,.0f} 元' if v0 else '沒減免就繳這些' if h0 else '先問縣府，沒減免就繳這個數'
    m0 = ('先打電話確認再照這個算' if s0 == 'say' else '先打電話確認' if s0 == 'half' else '減幾成先問縣府' if s0 == 'cut' else '115 年度，到 2027-03-19') if v0 else f'先打 <a class="tn" href="tel:{h0["n"].replace("-", "")}{"," + h0["x"] if h0.get("x") else ""}">{h0["n"]}</a>' if h0 else '打給經發局或建設處，問一句最準'
    lab = {'ok': '免繳', 'say': '免繳', 'half': '減半', 'cut': '減免'}
    tiles = ''.join((f'<a href="special-factory-{v[2]}.html"' if c in C or c in TL else '<button type="button"') + f' class="sfc {C[c]["st"] if c in C else "nil"}" data-c="{v[2]}" style="grid-area:{v[6] + 1}/{v[5] + 1}">{v[0]}<small>{lab[C[c]["st"]] if c in C else "先問"}</small>' + ('</a>' if c in C or c in TL else '</button>') for c, v in CTY.items())
    st = ''.join(f'<button type="button" class="sft" data-t2="{i}"><span>{t}</span><b>{b}</b><em></em></button>' for i, (t, b) in enumerate((('繳年費', '2027<i>3/19</i>'), ('改善做完', '填日期'), ('拿到特登', '2030<i>3/19</i>'), ('送用地計畫', '2032<i>3/19</i>'), ('特登到期', '2040<i>3/19</i>'))))
    det = [('2027-03-19：繳年費', ['每年 3 月 19 日前繳當年度的錢。', '沒繳，縣市政府會通知，30 天內要補。', '再不繳：納管中的會被駁回，有特登的會被廢止。'], f'{a("J0030152", "特定工廠登記辦法")}第 5、17 條'),
           ('改善計畫：核定起 2 年', ['從核定那天算，2 年內要做完。', '來不及，期滿前 3 個月之前送展延。', '最多延到 2030-03-19。'], f'{a("J0030152", "特定工廠登記辦法")}第 11 條'),
           ('2030-03-19：拿到特登', ['這天還沒拿到特定工廠登記，改善計畫的核定就失效。', '要附環保、消防、水源、廢水的證明。', '審查最長 6 個月，2029 年 9 月前送。'], f'{a("J0030152", "特定工廠登記辦法")}第 15 條'),
           ('2032-03-19：送用地計畫', ['非都市土地要變更編定的，用地計畫最晚這天送。', '核定後 2 年內要辦好工廠登記，最多再延 2 年。'], f'{a("J0030153", "用地變更審查辦法")}第 3、10 條'),
           ('2040-03-19：特登到期', ['特定工廠登記只到這天。', '在這之前，土地和建築物都要變合法，換成一般的工廠登記。'], f'{a("J0030152", "特定工廠登記辦法")}第 25 條')]
    dets = '<div class="sfd" data-d="c">' + (f'<h2>{nm(one)}：{C[one]["t"]}</h2><ul><li>{C[one]["how"]}</li><li>{C[one]["paid"]}</li></ul>' if one in C else f'<h2>{nm(one)}：先問縣府</h2><ul><li class="tl"><span><a href="{E(TL[one]["u"])}" rel="noopener" target="_blank">{TL[one]["t"]}</a> <a href="tel:{TL[one]["n"].replace("-", "")}">{TL[one]["n"]}</a></span></li><li>問：115 年度的減免，核定了沒？我們還沒讀到公告。</li></ul>' if one else '') + '</div>' + ''.join(f'<div class="sfd" data-d="{i}" data-z><h2>{h}</h2><ul>{"".join(f"<li>{t}</li>" for t in u)}</ul><p class="src">{s}</p></div>' for i, (h, u, s) in enumerate(det)) + HZ
    no = ''.join(f'<li>{t}</li>' for t in ('換公司或商號（事業主體）', '廠地、廠房加大', '改做不是低污染的產品', '把廠房給別人開工廠', '獨資換負責人、合夥換合夥人（繼承除外）'))
    inf = f"""<dialog id="info"><h2>怎麼查的</h2><dl><dt>年費</dt><dd>納管中繳「納管輔導金」，有特登繳「營運管理金」，算法一樣。</dd><dt>減免</dt><dd>2026 年 5 月修法後，縣市可以自己提減免，經濟部核定就能做。{"斜線的是還沒看到核定公告；只有新聞報導的，會寫明是新聞。其他都讀過縣市政府或經濟部的原文。" if any("新聞報導" in v["how"] for v in C.values()) else "這裡只放讀得到縣市政府或經濟部原文的，斜線的是還沒看到核定公告。"}</dd><dt>先問縣府</dt><dd>不代表沒有減免，是我們還沒讀到官方公告。打給縣市政府經發局或建設處最準。</dd><dt>期限</dt><dd>{a("J0030152", "特定工廠登記辦法")}、{a("J0030153", "用地變更審查辦法")}、{a("J0030043", "工廠管理輔導法")}第 28-5 到 28-13 條。</dd><dt>查閱日</dt><dd>{day}。這是整理，不是法律意見，最後以縣市政府認定為準。</dd><dt>也做了</dt><dd><a href="https://binchang2026.github.io/zh.html">全部免費工具</a></dd></dl><button type="button" class="x" data-close>知道了</button></dialog>"""
    ft = f'<p class="ft">查閱日 {day}<button type="button" data-faq>常見問題</button><button type="button" data-info>怎麼查的</button><a class="rg" href="factory-registration.html">一般工廠登記</a><a href="https://opsprooflab.github.io/author.html" rel="author noopener">Bin Chang</a><button type="button" class="tk" data-talk>留話給我</button></p>'
    data = json.dumps({'url': SITE + 'special-factory.html', 'day': day, 'one': CTY[one][2] if one else '', 'ym': x['ym'], 'k': {CTY[c][2]: [sm[c], sp[c]] for c in CTY}, 'n': {v[2]: v[1] for v in CTY.values()}, 'c': {CTY[c][2]: v for c, v in C.items()}, 'tel': {CTY[c][2]: v for c, v in F.get('tel', {}).items() if c not in C}}, ensure_ascii=False).replace('</', '<\\/')
    qa = ''.join(f'<details name="fq"{" open" if i == 0 else ""}><summary>{q}</summary><p>{t}</p></details>' for i, (q, t) in enumerate(Q))
    return head(title, desc, path, ld).replace(f'<link rel="stylesheet" href="style.css?v={VER}">', f'<link rel="stylesheet" href="style.css?v={VER}"><link rel="stylesheet" href="spec.css?v={VSP}">') + f"""<body class="spf" data-v="4"><header class="z1"><a class="bk" href="./">← 首頁</a><h1>{h1}</h1></header>
<nav class="z2" aria-label="五個期限"><div class="beam" aria-hidden="true"></div>{st}</nav>
<div class="tabs" role="tablist"><button type="button" data-t="4" class="on">縣市</button><button type="button" data-t="3">我的工廠</button><button type="button" data-t="5">怎麼做</button></div>
<section class="z3"><div><h2>現在到哪一步</h2><div class="sfg"><button type="button" data-s="0">納管中</button><button type="button" data-s="1">有特登了</button></div></div><div><h2><label for="sa">廠地多大</label></h2><div class="sfa"><input id="sa" type="number" inputmode="decimal" min="1" step="any"><div class="sfg"><button type="button" data-u="坪">坪</button><button type="button" data-u="m">m²</button></div><span id="soth">＝ 992 m²</span></div><input id="sl2" type="range" min="10" max="700" step="10" aria-label="廠地坪數"></div><div id="sdw"><h2><label for="sd">改善計畫哪天核定</label></h2><input id="sd" type="date" min="2020-03-20" max="2030-03-19"><p id="sdo"></p></div><p class="sfy">原本一年<b id="sf">{f0:,.0f}</b>元</p></section>
<section class="z4"><div class="sfh" role="status"><span class="nm" id="sn">{nm(c0)}</span><span class="am"><span id="sv">{p0}</span><i id="su"{" hidden" if s0 == "cut" else ""}>元</i></span><p><b id="so">{o0}</b><span id="sm">{m0}</span></p></div><div class="sfm" role="group" aria-label="選縣市">{tiles}</div><p class="sfk"><span><i class="ok"></i>有減免</span><span><i class="say"></i>沒看到核定</span>{'<span><i class="half"></i>減半</span>' if any(v["st"] == "half" for v in C.values()) else ""}<span><i></i>先問</span></p></section>
<section class="z5">{dets}<div class="sfn"><h2>有特登以後，不能做的事</h2><ul>{no}</ul></div><div class="sfb"><button type="button" class="hl" data-cal>加到行事曆</button><button type="button" data-cp>複製連結</button><button type="button" data-ask2>廠房要改、機台要排？留話給我</button></div></section>
<footer class="z6">{ft}</footer>{inf}<dialog id="faq"><h2>常見問題</h2>{qa}<button type="button" class="x" data-close>知道了</button></dialog><p class="toast" role="status"></p>
<script id="r" type="application/json">{data}</script><script src="spec.js?v={VSP}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>"""

VCN = hashlib.sha1(b''.join(open(f'src/{f}', 'rb').read() for f in ('count.css', 'count.js'))).hexdigest()[:8]
def count(x):
    """只有家數，沒有廠名"""
    C = [c for g in GROUPS for c in g[2]]; K = list(IND); W0 = x['months'][0]; path = 'factory-count.html'; A = x['rows']; sn = lambda i: IND[i][1].split('（')[0]
    cn = Counter((r['c'], i) for r in A for i in r['i']); cw = Counter((r['c'], i) for r in A for i in r['i'] if r['d'][:7] >= W0); T = Counter(r['c'] for r in A); TW = Counter(r['c'] for r in A if r['d'][:7] >= W0); pt = Counter(i for r in A for i in r['i']); pw = Counter(i for r in A for i in r['i'] if r['d'][:7] >= W0); K = [i for i in K if pt[i]]
    open(f'{OUT}/data/factories-by-county-industry.csv', 'w', encoding='utf-8').write('\ufeff' + '\r\n'.join(['縣市,行業代碼,行業,登記工廠家數,近12個月新登記'] + [f'{c},{i},{IND[i][1]},{cn[(c, i)]},{cw[(c, i)]}' for c in C for i in K]) + '\r\n')
    n = [[cn[(c, i)] for i in K] for c in C]; t3 = T.most_common(3); k3 = pt.most_common(3); J = {'c': [CTY[c][0] for c in C], 'f': [CTY[c][1] for c in C], 'u': [CTY[c][2] + '.html' for c in C], 'p': [[IND[i][0], sn(i), IND[i][2] + '.html' if i in x['inds'] else ''] for i in K], 'n': n, 'w': [[cw[(c, i)] for i in K] for c in C], 'ct': [T[c] for c in C], 'cw': [TW[c] for c in C], 'pt': [pt[i] for i in K], 'pw': [pw[i] for i in K], 't': len(A), 'tt': x['total'], 'tw': sum(TW.values()), 'mx': max(map(max, n)), 'd': x['fdate']}
    title = f'台灣有幾家工廠？{x["total"]:,} 家，各縣市 × 各行業一張圖｜新工廠雷達'; top = '、'.join(f'{CTY[c][1]} {v:,} 家' for c, v in t3); desc = f'全台登記工廠 {x["total"]:,} 家，最多的是{top}。點一格看那個縣市、那個行業有幾家，免費下載 CSV，也可以要名單。資料是經濟部登記工廠名錄。'
    faq = [('台灣有幾家工廠？', f'{x["fdate"]} 的登記工廠名錄裡，生產中的登記工廠有 {x["total"]:,} 家。廠房和馬力沒到標準的小工廠不用登記，所以實際更多。'), ('哪個縣市工廠最多？', f'{top}。'), ('哪一行工廠最多？', '、'.join(f'{sn(i)} {v:,} 家' for i, v in k3) + '。一家工廠登記好幾個行業，每個行業都算一次。')]
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': '新工廠雷達', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': '台灣有幾家工廠', 'item': SITE + path}]}, {'@type': 'Dataset', 'name': '台灣登記工廠家數，依縣市與行業', 'description': desc, 'url': SITE + path, 'license': 'https://data.gov.tw/license', 'isBasedOn': 'https://data.gov.tw/dataset/6569', 'isAccessibleForFree': True, 'spatialCoverage': '臺灣', 'dateModified': x['fdate'], 'creator': {'@type': 'Person', 'name': 'Bin Chang'}, 'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': SITE + 'data/factories-by-county-industry.csv'}]}, {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]}
    ol = ''.join(f'<div class="g"><p data-1="{one}"><b>{g}</b><i>{sum(T[c] for c in cs):,}</i></p><div>' + ''.join(f'<a href="{CTY[c][2]}.html" title="{CTY[c][1]}新工廠">{CTY[c][0]}</a>' for c in cs) + '</div></div>' for g, one, cs in GROUPS) + '<div class="g gi"><p data-1="業"><b>行業</b></p><div>' + ''.join(f'<a href="{IND[i][2]}.html" title="{IND[i][1]}新工廠">{IND[i][0]}</a>' for i in x['inds']) + '</div></div>'
    opt = lambda L, a: f'<option value="-1">{a}</option>' + ''.join(f'<option value="{i}">{E(q)}</option>' for i, q in enumerate(L)); ic = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M6 10l6 6 6-6M4 21h16"/></svg>'
    dl = ''.join(f'<a href="data/{f}.csv" download>{ic}<span>{t}</span><i>CSV</i></a>' for f, t in (('factories-by-county-industry', '縣市 × 行業'), ('new-factories-by-county', '每月新增，依縣市'), ('new-factories-by-industry', '每月新增，依行業')))
    return head(title, desc, path, ld).replace(f'<link rel="stylesheet" href="style.css?v={VER}">', f'<link rel="stylesheet" href="style.css?v={VER}"><link rel="stylesheet" href="count.css?v={VCN}">') + f'''<body class="lst ctn" data-v="4"><header class="z1"><a class="bk" href="./">← 首頁</a><h1>全台<b>{x["total"]:,}</b>家</h1><p>登記工廠</p></header><nav class="z2" aria-label="縣市與行業"><div class="beam" aria-hidden="true"></div>{ol}</nav>
<div class="tabs" role="tablist"><button type="button" data-t="3">數字</button><button type="button" data-t="4" class="on">地圖</button><button type="button" data-t="5">下載</button></div>
<section class="z3"><div class="ds2"><label>縣市<select id="dc">{opt(J['f'], '全台')}</select></label><label>行業<select id="dp">{opt([q[1] for q in J['p']], '全部行業')}</select></label></div><p class="bnn" aria-live="polite"><b id="bn">{x["total"]:,}</b><span id="bl">家登記工廠</span></p><div class="tpb"><h2 id="th">最多的 5 個縣市</h2><ol id="tp"></ol></div><ul id="fa"></ul></section>
<section class="z4" id="box"><div class="bar"><h2><span id="hn"></span><span id="hw"></span></h2><div class="md"><button type="button" data-m="n" class="on">家數</button><button type="button" data-m="q">特別多</button></div><span data-b="FS"></span></div><canvas id="hm" tabindex="0" role="img" aria-label="各縣市各行業的工廠家數"></canvas></section>
<section class="z5"><div id="cd"><h2>免費下載</h2><div class="dl">{dl}</div><p class="crd">寫明出處就能用。<button type="button" data-cite>複製出處</button></p><div class="fre">{"".join(f"<p><b>{q}</b><br>{a}</p>" for q, a in faq)}</div></div><div class="cta"><button type="button" class="go" data-send><span id="ask">跟 Bin 要工廠名單</span><span>→</span></button><a id="pg" href="./">看上個月的新工廠</a></div></section>
<footer class="z6"><a data-b="PV" href="{"special-factory" if SPEC else "factory-registration"}.html">上一頁</a><span data-b="CP"></span><a data-b="NX" href="{CTY[C[0]][2]}.html">下一頁</a>{foot(x)}</footer>{info(x)}<p class="toast" role="status"></p><script>window.DT={json.dumps(J, ensure_ascii=False, separators=(",", ":"))}</script><script src="count.js?v={VCN}"></script><script src="talk.js?v=d039fc2d" data-site="radar"></script>{VC}</body></html>'''

# Bing 和 AI 助理讀網頁不看樣式：<b>Taiwan</b><b>€3.36</b> 會讀成 Taiwan€3.36。相鄰的標籤中間補一個空格；flex、grid 版面不會動（1/1 加）
def unglue(s):
    h = s.find('<body')
    if h < 0: return s
    I = '(?:span|b|i|small|a|button|em|strong|label|u|s|abbr|time|option|output)'; P = re.compile(rf'((?:</{I}>)+)(?=<{I}\b)'); SK = re.compile(r'(?s)<(script|style|noscript|svg|pre|textarea)\b.*?</\1>|<!--.*?-->'); b = s[h:]
    T = lambda x: html.unescape(re.sub(r'<[^>]*>', '', SK.sub('', x)))
    def seg(p, q): return P.sub(lambda m: m[0] if re.match(r'<[^>]*>[元家件分秒人天個台張坪年月日站次倍]{1,2}<', b[p + m.end():p + m.end() + 300]) else m[0] + ' ' if re.search(r'[0-9A-Za-z%）)\u3400-\u9fff.?？!]$', T(b[max(0, p + m.start() - 400):p + m.start()])) and re.match(r'[0-9A-Za-z€$×（(\u3400-\u9fff–]', T(b[p + m.end():p + m.end() + 900])) else m[0], b[p:q])
    o = []; p = 0
    for k in SK.finditer(b): o += [seg(p, k.start()), k[0]]; p = k.end()
    return s[:h] + (''.join(o) + seg(p, len(b))).replace('</text><text', '</text> <text')      # 圖裡的字也一樣，畫面不變
def unglue_all():
    n = 0
    for d, _, fs in os.walk(OUT):
        for f in fs:
            if f.endswith('.html') and f not in ('factory-count.html', 'factory-registration.html'):      # 這兩頁雲端缺樣式，沒試過，先不動
                p = os.path.join(d, f); a = open(p, encoding='utf-8').read(); t = unglue(a)
                if t != a: open(p, 'w', encoding='utf-8').write(t); n += 1
    print('字黏在一起的頁補空格', n)

if __name__ == '__main__':
    main()
    try: unglue_all()      # 壞掉不影響網站上線
    except Exception as e: print('補空格沒做', repr(e)[:200])
    try: import readme; print('README', readme.make(OUT, 'radar'))      # 說明檔第一屏的數字跟著資料換；壞掉不影響上線
    except Exception as e: print('README left alone:', repr(e)[:200])
    try: import pagesfeed; print('pages.xml', pagesfeed.make(OUT, SITE, '新工廠雷達：全部頁面'))
    except Exception as e: print('pages.xml 沒產生', e)   # 少這個檔不影響網站上線
