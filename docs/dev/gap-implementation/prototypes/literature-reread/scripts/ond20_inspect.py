import sys
from collections import Counter
from PIL import Image
import numpy as np
im = Image.open(sys.argv[1]).convert('RGB')
a = np.asarray(im).astype(int)
print(a.shape)
c = Counter(map(tuple, a.reshape(-1, 3)))
for col, n in c.most_common(25):
    print(col, n)
# gridlines: columns / rows with many light-gray pixels
r, g, b = a[..., 0], a[..., 1], a[..., 2]
gray = (abs(r - g) < 8) & (abs(g - b) < 8) & (r > 180) & (r < 235)
cols = gray.sum(axis=0); rows = gray.sum(axis=1)
print('gray columns', [(i, int(v)) for i, v in enumerate(cols) if v > 0.5 * a.shape[0]])
print('gray rows', [(i, int(v)) for i, v in enumerate(rows) if v > 0.5 * a.shape[1]])
