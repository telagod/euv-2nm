"""Compare full-resolution NLE playback against the same source frames."""
import sys, cv2, json, numpy as np
from PIL import Image
from pathlib import Path
from edit import ROOT
folder=Path(sys.argv[-1])
edit=json.loads((folder/'reopen.json').read_text())
frames=edit['blender_decoded']
cap=cv2.VideoCapture(str(ROOT/'NXE-Cycles-4K.mp4'))
errors={}
for frame in frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES,frame-1)
    ok,pic=cap.read()
    assert ok
    with Image.open(folder/(str(frame)+'.png')) as f:
        assert f.mode=='RGB' and f.size==(3840,2160)
        got=np.array(f)
    errors[frame]=float(cv2.absdiff(got,cv2.cvtColor(pic,cv2.COLOR_BGR2RGB)).mean())
cap.release()
print('RGB MAE / 255',errors)
assert max(errors.values())<4
# This channel uses the VSE's display transform. Compare low-frequency
# image structure to the original 4K plates independently of the grade.
def luminance(file,size):
    with Image.open(file) as im:
        assert im.size==size
        grey=np.asarray(im.resize((384,216),Image.Resampling.BOX).convert('L'))
    return cv2.GaussianBlur(grey,(5,5),1.15).ravel()
structure={}
for name in edit['native_tests']:
    a=luminance(folder/name,(384,216))
    b=luminance(ROOT/'camera'/name,(3840,2160))
    structure[name]=float(np.corrcoef(a,b)[0,1])
    assert structure[name]>.90,(name,structure[name])
print('Native strips',structure)
(folder/'playback.json').write_text(json.dumps(dict(rgb_mae_255=errors,native_correlation=structure),indent=2)+'\n')
