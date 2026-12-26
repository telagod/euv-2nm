"""Four paired camera negatives, with matching frame numbers on both sides."""
from PIL import Image,ImageDraw,ImageFont

def sheet(dest,heading,note,columns,rows,reel='Machine'):
    canvas=Image.new('RGB',(1944,2470),'#08111e')
    draw=ImageDraw.Draw(canvas)
    def font(n):
        return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n,index=2)
    draw.text((32,14),'W17    /    '+heading,font=font(49),fill='#f4f7fa')
    draw.text((1906,42),note,anchor='ra',font=font(25),fill='#90c5cc')
    for i,name in enumerate(columns):
        draw.text((32+i*952,97),name,font=font(29),fill='#86e4d0' if i else '#b8c8de')
    for j,(f,title,left,right) in enumerate(rows):
        y=153+j*579
        for i,path in enumerate((left,right)):
            with Image.open(path) as im:
                canvas.paste(im.resize((928,522),Image.Resampling.LANCZOS),(32+952*i,y))
        draw.text((34,y+525),title,font=font(25),fill='#edf3fd')
        draw.text((1912,y+525),'%s    /    %04d'%(reel,f),anchor='ra',font=font(24),fill='#86e4d0')
    canvas.save(dest,quality=96)
