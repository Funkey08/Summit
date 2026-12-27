"""Export the finished gouache peaks as an app look: assets/looks/g-gouache/<peak>/h12.00.jpg + h21.00.jpg
(1280x820, sRGB, no alpha, JPEG q90) and look.json. Usage: python export_look.py <renders dir> <worktree> <peak>..."""
import json
import sys
from pathlib import Path

from PIL import Image

src, wt, peaks = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
out = wt / 'assets' / 'looks' / 'g-gouache'
out.mkdir(parents=True, exist_ok=True)
for peak in peaks:
    d = out / peak
    d.mkdir(exist_ok=True)
    for hh in ('12.00', '21.00'):
        im = Image.open(src / f'{peak}-h{hh}-app.png').convert('RGB')
        assert im.size == (1280, 820), im.size
        im.save(d / f'h{hh}.jpg', 'JPEG', quality=90)
(out / 'look.json').write_text(json.dumps({
    'format': 'summit-looks/1', 'id': 'g-gouache', 'name': 'Storybook', 'frame': 'app-1280x820',
    'projection': False, 'order': 60}, indent=1) + '\n')
print('exported', peaks)
