import json,sys
from pathlib import Path
o=Path(sys.argv[1]); cut=json.loads((o/"work/cut.json").read_text(encoding="utf-8"))
fr=[json.loads(l) for l in (o/"work/a/frames.ndjson").read_text(encoding="utf-8").splitlines()]
starts=[i for i,f in enumerate(fr) if "people" in f]
pick=sorted({*starts,*[s-1 for s in starts if s],*range(60,len(fr),120),len(fr)-1})
json.dump({"note":"Reported by the page in an exact render of TEST002; written by artifacts/evidence/VS4.4/sample_frames.py","cut":cut,"storyboard":json.loads((o/"storyboard.json").read_text(encoding="utf-8")),"thumbnail":json.loads((o/"work/s/thumbnail_probe.json").read_text(encoding="utf-8")),"frames":[fr[i] for i in pick]},open("backend/tests/fixtures/episodes/test002_frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,separators=(",",":"))
print(starts,len(pick))
