import sys, os, html, subprocess
from PIL import Image, ImageChops
S=sys.argv[1]; D=sys.argv[2]; names=sys.argv[3:]
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for n in names:
    src=open(f"{D}/{n}.mmd").read()
    page=f"""<!doctype html><html><head><meta charset="utf-8"><style>body{{margin:0;background:#fff}} #w{{width:1200px;padding:24px}}</style></head>
<body><div id="w"><pre class="mermaid">{html.escape(src)}</pre></div>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{startOnLoad:true, theme:'default', themeVariables:{{fontFamily:'-apple-system,Helvetica,Arial,sans-serif', fontSize:'16px'}}}});</script></body></html>"""
    hp=f"{S}/mm-{n}.html"; open(hp,"w").write(page); raw=f"{S}/mm-{n}.png"
    subprocess.run([chrome,"--headless=new","--disable-gpu","--hide-scrollbars",f"--user-data-dir={os.environ.get('CHROME_PROFILE', S + '/chrome-prof')}","--virtual-time-budget=10000","--force-device-scale-factor=2","--window-size=1250,2600",f"--screenshot={raw}",f"file://{hp}"],capture_output=True)
    im=Image.open(raw).convert("RGB"); b=ImageChops.difference(im,Image.new("RGB",im.size,(255,255,255))).getbbox(); p=30
    c=im.crop((max(b[0]-p,0),max(b[1]-p,0),min(b[2]+p,im.width),min(b[3]+p,im.height))); c.save(f"{D}/{n}.png",optimize=True)
    print(n, c.size)
