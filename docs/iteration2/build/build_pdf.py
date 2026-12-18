# Generates ADMBD-2026-27-group17-it2.pdf from ADMBD-2026-27-group17-it2.md.
# Run from docs/iteration2: python build/build_pdf.py (needs pandoc, poppler-utils and playwright).
import os
import re,subprocess,asyncio,html as H
from playwright.async_api import async_playwright
subprocess.run(["pandoc","ADMBD-2026-27-group17-it2.md","-f","gfm","-t","html","-s","--metadata","title=ADMBD Group 17 – Final Report","-o","raw.html"],check=True)
h=open("raw.html").read()
h=re.sub(r'<header id="title-block-header">[\s\S]*?</header>','',h); h=re.sub(r'<style>[\s\S]*?</style>','',h)
h=h.replace('</head>','<link rel="stylesheet" href="build/pretty.css"></head>')
# remove title h1/h2 (first h1 + following h2)
h=re.sub(r'<h1 class="title">[^<]*</h1>','',h)
h=re.sub(r'<h1 id="ride-hailing-platform-tvde">Ride-Hailing Platform \(TVDE\)</h1>\s*<h2[\s\S]*?</h2>','',h,count=1)
# 'How This Report Is Organised' and traceability become h1-level page? keep as h2 but start on new page via wrapper
h=h.replace('<h2 id="how-this-report-is-organised">','<h1 id="how-this-report-is-organised">',1).replace('How This Report Is Organised</h2>','How This Report Is Organised</h1>',1)
# badges
def badge(m):
    t=m.group(1)
    cls=None
    if re.match(r'(Implemented and (tested|measured)|Implemented;|Implemented$|Implemented \()',t): cls='b-ok'
    if re.match(r'(Partly|Partially)',t): cls='b-part'
    if re.match(r'Proposed only',t): cls='b-no'
    return f'<td><span class="badge {cls}">{t}</span></td>' if cls else m.group(0)
def tbl74(m):
    return re.sub(r'<td>([^<]{0,90})</td>',badge,m.group(0))
h=re.sub(r'<table>[\s\S]*?</table>',lambda m: tbl74(m) if ('Status' in m.group(0)[:400]) else m.group(0),h)
h=re.sub(r'<strong>\[(TO COMPLETE|TO CONFIRM)([^\]]*)\]</strong>',lambda m:f'<span class="todo"><strong>[{m.group(1)}{m.group(2)}]</strong></span>',h)
# collect headings
heads=re.findall(r'<h([12])\s+id="([^"]+)"[^>]*>([\s\S]*?)</h\1>',h)
cover=f'''<section class="cover"><div><div class="band"><div class="inst">Instituto Superior de Engenharia do Porto · Database Administration (ADMBD) · 2026/2027</div>
<h1 class="ct">Ride-Hailing Platform (TVDE)</h1><div class="sub">Final Report — Iterations 1 and 2<br>Specification, Implementation and Demonstration</div></div>
<div class="meta"><p style="margin-top:34px;font-weight:600;color:#1F3A5F">Group 17</p><table>
<tr><td>1221715</td><td>Jorge Cruz</td></tr><tr><td>1131504</td><td>Joana Soares</td></tr><tr><td>1201806</td><td>João Veríssimo</td></tr><tr><td>1250522</td><td>João Fonseca</td></tr><tr><td>1211622</td><td>Rafael Fonseca</td></tr></table>
<p style="margin-top:22px"><strong>Teaching staff:</strong> Paulo Matos and Ricardo Almeida</p>
<p><strong>Repository:</strong> <a href="https://github.com/LadyCiaradh/ADMBD-2026-27-group17">github.com/LadyCiaradh/ADMBD-2026-27-group17</a> — tag <code>iteration2</code></p></div></div>
<div class="foot">PostgreSQL 17 · MongoDB 8.0 · Docker Compose — Porto, December 2026</div></section>'''
def toc(pages):
    items=[]
    for lv,i,t in heads:
        t=re.sub('<[^>]+>','',t)
        if lv=='2' and not re.match(r'(\d+\.\d+|[AB]\.\d+)\s',t): continue
        p=pages.get(i,'')
        items.append(f'<li class="l{lv}"><span class="t"><a href="#{i}">{t}</a></span><span class="dots"></span><span>{p}</span></li>')
    return '<section class="toc"><h1 id="toc">Contents</h1><ol>'+''.join(items)+'</ol></section>'
hdr='<div style="font-size:7.5px;font-family:Open Sans,Arial;color:#6b7686;width:100%;margin:0 1.6cm;display:flex;justify-content:space-between;border-bottom:0.5px solid #ccd;padding-bottom:3px"><span>ADMBD 2026/2027 · Group 17</span><span>Ride-Hailing Platform (TVDE) — Final Report</span></div>'
ftr='<div style="font-size:7.5px;font-family:Open Sans,Arial;color:#6b7686;width:100%;text-align:center;"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'
async def render(htmltext,out,hf=True):
    open("pretty.html","w").write(htmltext)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        pg=await b.new_page()
        await pg.goto("file://"+os.path.abspath("pretty.html")); await pg.wait_for_load_state("networkidle")
        # hide header on cover via page ranges not possible; acceptable
        await pg.pdf(path=out,format="A4",print_background=True,display_header_footer=hf,header_template=hdr,footer_template=ftr,margin={"top":"1.6cm","bottom":"1.3cm","left":"1.6cm","right":"1.6cm"})
        await b.close()
def build(pages):
    body=h.split('<body>')[1].split('</body>')[0]
    return h.split('<body>')[0]+'<body>'+toc(pages)+body+'</body></html>'
asyncio.run(render(build({}),"pass1.pdf"))
# find pages
n=int(re.search(r'Pages:\s+(\d+)',subprocess.run(["pdfinfo","pass1.pdf"],capture_output=True,text=True).stdout).group(1))
txt=[subprocess.run(["pdftotext","-layout","-f",str(k),"-l",str(k),"pass1.pdf","-"],capture_output=True,text=True).stdout for k in range(1,n+1)]
pages={}; start=3
for lv,i,t in heads:
    t=H.unescape(re.sub('<[^>]+>','',t)).strip()
    key=re.sub(r'\s+',' ',t)[:38]
    for k in range(start,n+1):
        page=re.sub(r'\s+',' ',txt[k-1])
        if key in page:
            pages[i]=k; start=k; break
asyncio.run(render(build(pages),"body.pdf"))
asyncio.run(render(h.split('<body>')[0]+'<body>'+cover+'</body></html>',"cover.pdf",hf=False))
subprocess.run(["pdfunite","cover.pdf","body.pdf","pretty.pdf"],check=True)
print(n, len(pages), len(heads))
