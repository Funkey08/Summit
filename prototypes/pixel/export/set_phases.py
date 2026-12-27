"""Set a layer folder's phase -> keyframe map entries: set_phases.py DIR dawn=dawn goldenAM=dawn"""
import json, os, sys
p = os.path.join(sys.argv[1], 'palettes.json')
d = json.load(open(p))
for kv in sys.argv[2:]:
    k, v = kv.split('=')
    assert v in d['keyframes'], v
    d['phases'][k] = v
json.dump(d, open(p, 'w'), indent=1)
print(d['phases'])
