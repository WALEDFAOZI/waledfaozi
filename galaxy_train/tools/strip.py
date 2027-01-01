# شريط صور: python3 tools/strip.py out name count
import sys; from PIL import Image
n,c=sys.argv[2],int(sys.argv[3]); I=[Image.open(f'shots/{n}{i}.jpg') for i in range(c)]; w,h=I[0].size; s=Image.new('RGB',(w*c,h)); [s.paste(x,(i*w,0)) for i,x in enumerate(I)]; s.save(f'shots/{sys.argv[1]}.jpg')
