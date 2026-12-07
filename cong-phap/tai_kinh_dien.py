# -*- coding: utf-8 -*-
"""Tải Hán văn và ảnh cổ bản; Python 3.9+, không cần thư viện ngoài.
Chạy: python3 tai_kinh_dien.py
Kết quả: Kinh_dien_Han_van.zip, manifest và nhật ký lỗi.
"""
import urllib.request, urllib.parse, urllib.error, json, time, pathlib, hashlib, html, zipfile
BOOKS = [
 ('01_Dich_Can_Kinh','易筋經','易筋經',False),
 ('02_Tay_Tuy_Kinh','洗髓經','洗髓經',True),
 ('03_Thai_Cuc_Quyen','太極拳經','太極拳經',False),
 ('04_Hoang_De_Noi_Kinh','黃帝內經','黃帝內經',True),
 ('05_Chu_Dich_Tham_Dong_Khe','周易參同契','周易參同契/全覽',False),
 ('06_Ngo_Chan_Thien','悟真篇','悟真篇',False),
 ('07_Tinh_Menh_Khue_Chi','性命圭旨','性命圭旨',True),
 ('08_Tang_Dien_Noi_Cong','增演易筋洗髓內功圖說','增演易筋洗髓內功圖說',True)
]
SCANS = [
 ('SSID-13617977_易筋經_洗髓經.pdf','4e7379f19c3b53a519e9c695401ec6f5af7ccb93'),
 ('CNTS-00047968183_性命圭旨._1-4-_尹繼先_著.pdf','9707147e43880fe5980f36ecc1428b3c75c6bc54')
]
API='https://zh.wikisource.org/w/api.php'
UA='ClassicalTextPersonalArchive/1.0 (personal research; https://github.com/bdx0/html)'
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    for i in range(3):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or i==2:raise
            retry=e.headers.get('Retry-After','')
            time.sleep(max(10*(i+1),int(retry) if retry.isdigit() else 0))
        except OSError:
            if i==2:raise
            time.sleep(10*(i+1))
def api(**params):
    d=json.loads(fetch(API+'?'+urllib.parse.urlencode(dict(params,format='json',formatversion=2))))
    if 'error' in d:raise RuntimeError(str(d['error']))
    time.sleep(1.5)
    return d
def main():
    root=pathlib.Path('Kinh_dien_Han_van');root.mkdir(exist_ok=True)
    manifest=[];errors=[]
    for folder,zh,start,children in BOOKS:
        dest=root/folder;dest.mkdir(exist_ok=True)
        pending=[start];seen=set();index=[];missing=[]
        while pending:
            title=pending.pop(0)
            if title in seen:continue
            seen.add(title);print(folder,title,flush=True)
            try:
                p=api(action='parse',page=title,prop='text|links|revid',redirects=1,variant='zh-hant')['parse']
                actual=p['title'];url='https://zh.wikisource.org/wiki/'+urllib.parse.quote(actual)
                fn=f'{len(index)+1:03d}.html'
                content='<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><base href="https://zh.wikisource.org/"><style>body{max-width:960px;margin:20px auto;padding:12px;font:18px/1.8 serif}img{max-width:100%;height:auto}</style><h1>'+html.escape(actual)+'</h1><p>來源：<a href="'+url+'">'+html.escape(url)+'</a>；版本：'+str(p.get('revid',''))+'；<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>（維基文庫編輯內容）</p>'+p['text']+'</html>'
                (dest/fn).write_text(content,encoding='utf-8');index.append((fn,actual))
                if children:
                    for l in p.get('links',[]):
                        name=l.get('title','')
                        if name.startswith(zh+'/') and name not in seen and l.get('exists',True):pending.append(name)
            except Exception as e:
                missing.append(title);errors.append(f'{title}: {e}')
        (dest/'index.html').write_text('<meta charset="utf-8"><h1>'+html.escape(zh)+'</h1><ul>'+''.join('<li><a href="'+f+'">'+html.escape(t)+'</a></li>' for f,t in index)+'</ul>',encoding='utf-8')
        manifest.append({'book':zh,'pages':index,'missing':missing})
    for name,sha in SCANS:
        try:
            b=fetch('https://commons.wikimedia.org/wiki/Special:FilePath/'+urllib.parse.quote(name))
            if not b.startswith(b'%PDF') or hashlib.sha1(b).hexdigest()!=sha:raise ValueError('PDF hoặc SHA-1 không khớp')
            (root/name).write_bytes(b)
        except Exception as e:errors.append(f'{name}: {e}')
    (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (root/'NHAT_KY.txt').write_text('Chưa khảo đính cổ bản. Kiểm tra nội dung và phần thiếu.\n'+'\n'.join(errors),encoding='utf-8')
    with zipfile.ZipFile(root.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for p in root.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(root.parent))
    print('Đầu ra:',root.with_suffix('.zip'),'— số lỗi:',len(errors))
if __name__=='__main__':main()
