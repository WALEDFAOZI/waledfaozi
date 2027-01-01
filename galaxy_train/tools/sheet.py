import sys
from PIL import Image
n=sys.argv[2:]; I=[Image.open(f'shots/{x}.png').convert('RGB') for x in n]; w,h=I[0].size; c=2 if len(I)>2 and w>h else min(len(I),4) if h>w else 1; r=-(-len(I)//c); s=Image.new('RGB',(w*c,h*r))
for i,m in enumerate(I): s.paste(m,(i%c*w,i//c*h))
s.thumbnail((1900,1900)); s.save('shots/'+sys.argv[1]+'.jpg',quality=90)
