import sys; sys.path.insert(0,'tools')
import placement as P, numpy as np
g=P.Ground()
for a in sys.argv[1:]:
    x0,x1,z0,z1,s=map(float,a.split(','))
    xs=np.arange(x0,x1+1,s); print('      '+' '.join('%5.0f'%x for x in xs))
    for z in np.arange(z0,z1+1,s):
        print('%5.0f'%z,' '.join('%5.1f'%h+('~' if g.wet(np.array([[x,h+.7,z]]))[0] else ' ') for x in xs for h in [g.top(np.array([x]),np.array([z]))[0]]))
