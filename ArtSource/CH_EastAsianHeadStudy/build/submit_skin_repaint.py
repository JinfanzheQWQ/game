"""One reviewed 1K skin texture task; credentials stay in the existing client."""
import sys,json,uuid,hashlib
from pathlib import Path
from urllib.request import Request,build_opener
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Tools'))
import runninghub as rh
asset=ROOT/'ArtSource/CH_EastAsianHeadStudy'
board=asset/'facepaint/repaint-board.png'
private=ROOT/'.local-art/skin-repaint-001'
private.mkdir(exist_ok=True,mode=0o700)
# Quote verified on the official model's price tab before this one task.
quote={'model':'Dola Seedream 5.5 Image To Image','source':'https://www.runninghub.ai/zh-cn/call-api/api-detail/2134102100000100019','input_images':1,'input_price_usd':.008,'output_1k_price_usd':.02,'expected_total_usd':.028,'resolution':'1K','enhancements':False}
(asset/'facepaint/price-check.json').write_text(json.dumps(quote,indent=2))
with rh.generation_guard():
    rh.generation_slot()
    receipt=private/'upload.json'
    if not receipt.exists():
        base,key=rh.configuration(require_key=True)
        boundary='rh-paint-'+uuid.uuid4().hex
        data=(('--'+boundary+'\r\nContent-Disposition: form-data; name="file"; filename="skin-repaint-layout.png"\r\nContent-Type: image/png\r\n\r\n').encode()+board.read_bytes()+('\r\n--'+boundary+'--\r\n').encode())
        req=Request(base+'/openapi/v2/media/upload/binary',data=data,method='POST',headers={'Authorization':'Bearer '+key,'Content-Type':'multipart/form-data; boundary='+boundary})
        # No redirect, no automatic retry, and no credential in receipt/output.
        with build_opener(rh.NoRedirect()).open(req,timeout=45) as response:result=json.loads(response.read())
        rh.save(receipt,json.loads(json.dumps(result).replace(key,'[REDACTED]')))
        print(json.dumps({'upload_code':result.get('code'),'upload_message':result.get('message'),'data_fields':list((result.get('data') or {}).keys())}))
    result=json.loads(receipt.read_text())
    url=(result.get('data') or {}).get('download_url')
    if not url:raise RuntimeError('Upload response has no download_url; generation was not submitted')
prompt='''Use case: style-transfer. This is a technical skin-albedo repaint for an existing 3D East Asian male character, not a new character design. Edit ONLY the large right square panel (x=256..1023,y=128..895). Keep the entire 1024x1024 board, reference panel, panel borders and layout EXACTLY unchanged. The small left portrait is material/style reference only. The large right panel is the exact fixed model layout: preserve every facial landmark, outline, ears, eyes, nose, lips, closed-mouth slight smile, proportions and bald scalp position pixel for pixel. Keep the head BALD; never copy hair from the reference, never add a beard, never change the camera or crop. Paint warm tan matte human skin with subtle natural color variation, restrained fine pores, delicate cheek/nose redness, faint individual eyebrow fibers and natural muted lips. Match the crafted stylized 3D quality of the left portrait, still visibly adult East Asian. Remove waxy plastic flatness. Albedo-style even frontal illumination: no directional cast shadow, no baked specular glints, no dramatic lighting, no gloss. Preserve right-panel gray background. Do not reshape or enlarge features. Do not beautify into a different person, do not add objects, do not move anything. Output exactly one same-layout square board.'''
spec={'mode':'image-to-image','body':{'prompt':prompt,'imageUrls':[url],'resolution':'1K','outputFormat':'png','watermark':'false','background':'opaque','optimizePromptMode':'standard'}}
rh.save(private/'request.json',spec)
(asset/'facepaint/prompt.txt').write_text(prompt+'\n')
(asset/'facepaint/input-provenance.json').write_text(json.dumps({'layout':'layout.png','board':'repaint-board.png','board_sha256':hashlib.sha256(board.read_bytes()).hexdigest(),'reference':'../Concepts/early-settler-east-asian-002.png','mode':'one input board, one output at 1K','purpose':'skin albedo only; inspect registration before applying','source_revision':'r12'},indent=2))
rh.submit(private/'request.json','head-skin-repaint-001',confirmed=True)
