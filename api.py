"""給 AI 智能體和程式讀的 JSON，放在 _site/api/v1/。不用伺服器、不用金鑰。
build.py 寫完網頁之後才叫它；這裡壞掉只代表這次沒有 api，網站照樣上線。"""
import json, os, shutil
from collections import Counter
LIC = {'name': 'Open Government Data License, version 1.0 (Taiwan)', 'url': 'https://data.gov.tw/license', 'attribution': 'Industrial Development Administration, Ministry of Economic Affairs, Taiwan: list of registered factories. Arranged by New Factory Radar.'}
EN_C = {'臺北市': 'Taipei', '新北市': 'New Taipei', '基隆市': 'Keelung', '桃園市': 'Taoyuan', '新竹市': 'Hsinchu City', '新竹縣': 'Hsinchu County', '宜蘭縣': 'Yilan', '苗栗縣': 'Miaoli', '臺中市': 'Taichung', '彰化縣': 'Changhua', '南投縣': 'Nantou', '雲林縣': 'Yunlin', '嘉義市': 'Chiayi City', '嘉義縣': 'Chiayi County', '臺南市': 'Tainan', '高雄市': 'Kaohsiung', '屏東縣': 'Pingtung', '澎湖縣': 'Penghu', '花蓮縣': 'Hualien', '臺東縣': 'Taitung', '金門縣': 'Kinmen', '連江縣': 'Matsu (Lienchiang)'}
EN_I = {'25': 'Metal products', '29': 'Machinery', '22': 'Plastic products', '08': 'Food', '30': 'Motor vehicles and parts', '31': 'Bicycles, motorcycles, ships and other transport', '28': 'Electrical equipment', '26': 'Electronic components', '33': 'Other manufacturing', '27': 'Computers, electronics and optical', '11': 'Textiles', '23': 'Glass, cement, ceramics and other minerals', '19': 'Paint, cleaning, cosmetics and other chemical products', '32': 'Furniture', '24': 'Basic metals', '16': 'Printing', '15': 'Paper', '14': 'Wood and bamboo', '21': 'Rubber products', '12': 'Clothing', '18': 'Chemical materials and fertiliser', '13': 'Leather, fur and shoes', '09': 'Beverages', '20': 'Medicines', '17': 'Petroleum and coal products', '10': 'Tobacco'}

def make(OUT, SITE, year, months, fdate, IND):
    A = f'{OUT}/api/v1'; shutil.rmtree(f'{OUT}/api', ignore_errors=True); os.makedirs(f'{A}/new'); B = SITE + 'api/v1/'
    assert set(EN_I) >= set(IND), 'industry without an English name'
    W = lambda f, o: open(f'{A}/{f}', 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, separators=(',', ':')) + '\n')
    def rec(r): return {'date': r['d'], 'name': r['n'], **({'tax_id': r['u']} if r.get('u') else {}), 'city': EN_C[r['c']], 'city_zh': r['c'], 'district_zh': r['t'], 'kind': 'special' if r['s'] else 'new', 'industries': r['i'], 'products_zh': r['p']}
    L = []
    for m in months:
        R = [r for r in year if r['d'][:7] == m]; k = Counter(r['s'] for r in R)
        W(f'new/{m}.json', {'month': m, 'updated': fdate, 'new': k[0], 'special': k[1], 'factories': [rec(r) for r in R]})
        L.append({'month': m, 'new': k[0], 'special': k[1], 'url': f'{B}new/{m}.json'})
    assert sum(x['new'] + x['special'] for x in L) == len(year)
    W('latest.json', json.load(open(f'{A}/new/{months[-1]}.json', encoding='utf-8')))
    W('index.json', {'name': 'Newly registered factories in Taiwan', 'version': '1', 'description': 'Every factory registered in Taiwan in the last 12 full months, with date, city, industry and products. For people who sell machines, tools, transport or insurance to new factories.', 'updated': fdate, 'checked': 'daily', 'price': 'free', 'key': 'none', 'months': L,
        'endpoints': [{'method': 'GET', 'url': B + 'latest.json', 'what': 'Newest full month'}, {'method': 'GET', 'url': B + 'new/{YYYY-MM}.json', 'what': 'One month. The last 12 full months are kept'}],
        'fields': {'date': 'Day the registration was approved', 'name': 'Factory name, Traditional Chinese', 'tax_id': '8-digit tax ID of the company. Missing when the register has none. Look it up at the address in "check_a_company"', 'city': 'City or county, English', 'city_zh': 'City or county, Chinese', 'district_zh': 'District or township, Chinese', 'kind': '"new": an ordinary new registration. "special": special factory registration (特定工廠), a factory that was already running and has now registered. Do not count the two together as new factories', 'industries': 'Two-digit industry codes, names in "industries"', 'products_zh': 'Registered product groups, Chinese'},
        'industries': [{'code': k, 'name': EN_I[k], 'name_zh': IND[k][1]} for k in sorted(IND)],
        'read_this_first': ['The official list only has factories in operation today. A factory that registered and closed again is not here, so older months read a little low.', 'Registration day is not the day production started.', 'Names of owners, phone numbers and street addresses are in the official file but not here.'],
        'license': LIC, 'openapi': B + 'openapi.json', 'check_a_company': 'https://binchang2026.github.io/taiwan-factory-check/api/v1/index.json', 'for_people': SITE, 'contact': SITE})
    s = lambda t, **k: {'type': t, **k}; ar = lambda i: {'type': 'array', 'items': i}; ob = lambda p, r=None: {'type': 'object', 'properties': p, 'required': r or list(p)}
    F = ob({'date': s('string', format='date'), 'name': s('string'), 'tax_id': s('string'), 'city': s('string'), 'city_zh': s('string'), 'district_zh': s('string'), 'kind': s('string', enum=['new', 'special']), 'industries': ar(s('string')), 'products_zh': ar(s('string'))}, ['date', 'name', 'city', 'city_zh', 'district_zh', 'kind', 'industries', 'products_zh'])
    M = ob({'month': s('string'), 'updated': s('string', format='date'), 'new': s('integer'), 'special': s('integer'), 'factories': ar(F)}); ok = {'200': {'description': 'One month of registrations, newest first', 'content': {'application/json': {'schema': M}}}}
    W('openapi.json', {'openapi': '3.1.0', 'info': {'title': 'Newly registered factories in Taiwan', 'version': '1.0.0', 'description': 'Read "kind" before you count: only "new" is a new factory.', 'license': {'name': LIC['name'], 'url': LIC['url']}, 'contact': {'name': 'Bin Chang', 'url': 'https://opsprooflab.github.io/author.html'}}, 'servers': [{'url': B.rstrip('/')}], 'paths': {
        '/latest.json': {'get': {'operationId': 'latestMonth', 'summary': 'Newest full month', 'responses': ok}},
        '/new/{month}.json': {'get': {'operationId': 'month', 'summary': 'One month, last 12 full months only', 'parameters': [{'name': 'month', 'in': 'path', 'required': True, 'schema': {'type': 'string', 'pattern': '^20[0-9]{2}-[0-9]{2}$'}, 'example': months[-1]}], 'responses': {**ok, '404': {'description': 'Older than 12 months, or not over yet'}}}}}})
    return f'{len(months)} months, {len(year)} registrations'
