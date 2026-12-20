"""Combine local or Colab predictions for remaining disagreements and export validated additions."""
from pathlib import Path
from scripts.release.build_baseline import OUT as BASELINE
from src.recovery import candidate_audit as audit
from src.recovery import sravaani_inference as inference
from src.recovery import sravaani_validation as validation
from src.transcription.transcribe import read, save

WORK=Path('outputs/sravaani-remaining')
DEST=Path('deliverables/SraVaani-remaining')
def prepare():
    old=audit.idx(Path('outputs/sravaani501/selection.jsonl'))
    protected=audit.idx(BASELINE/'training/metadata.jsonl')
    extra=audit.idx(Path('deliverables/SraVaani-501/additional-training/metadata.jsonl'))
    assert len(old)==501 and len(protected)==164 and len(extra)==75 and set(extra)<=set(old)
    rows=[r for r in read(inference.DATA/'metadata.jsonl') if r['verification']=='disagreement'
          and r['id'] not in old and r['id'] not in protected]
    assert len(rows)==2376 and len({r['clip_sha256'] for r in rows})==2376
    save(WORK/'selection.jsonl',rows)
    *_,base=validation.inputs(work=WORK)
    for name,flag in [('priority',True),('rest',False)]:
        save(WORK/name/'selection.jsonl',[r for r in rows if (r['id'] in base)==flag])

def cloud_result():
    import json,zipfile
    for path in Path('downloads').glob('remaining-results*.zip'):
        try:
            with zipfile.ZipFile(path) as z:
                item=z.getinfo('remaining-predictions.jsonl')
                if item.file_size>16_000_000:continue
                preds=[json.loads(line) for line in z.read(item).splitlines()]
            expected=read(WORK/'rest/selection.jsonl')
            if len(preds)==len(expected) and all(
                p['id']==r['id'] and p['clip_sha256']==r['clip_sha256'] and
                all(isinstance(p[key],str) for key in ('tdt','ctc')) for r,p in zip(expected,preds)):
                return preds
        except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile):
            continue

def rest():
    cloud=cloud_result()
    if not cloud:
        inference.infer(WORK/'rest',stop=cloud_result)
        cloud=cloud_result()
    tail=cloud or read(WORK/'rest/predictions.jsonl')
    print('Colab' if cloud else 'Local',len(tail))
    save(WORK/'predictions.jsonl',read(WORK/'priority/predictions.jsonl')+tail)

def confirm_speakers():
    sample,_,orig,selected,_,base=validation.inputs(work=WORK)
    e=audit.idx(WORK/'checks/evidence.jsonl')
    audit.confirm(sorted(base),e,orig,selected,sample)
    save(WORK/'checks/retested.jsonl',[e[k] for k in sorted(base)])

if __name__=='__main__':
    prepare()
    inference.infer(WORK/'priority')
    validation.measure(work=WORK)
    confirm_speakers()
    rest()
    validation.assess(remaining=True, work=WORK, destination=DEST)
