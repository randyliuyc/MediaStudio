from PIL import Image,ImageOps
out=Image.new('RGB',(780,4*220))
for j,idx in enumerate([0,10,33,38,53,60,67,68]):
 im=Image.open('decoded/%s.png'%idx).resize((390,219),Image.Resampling.LANCZOS)
 out.paste(ImageOps.grayscale(im) if j%2 else im,(j%2*390,j//2*220))
out.save('mobile.png')
