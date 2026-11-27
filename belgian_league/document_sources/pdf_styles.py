import io
import matplotlib
matplotlib.use('Agg')
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from PIL import Image as PILImage
OUT='output/pdf/Belgian_Soccer_League_Initial_Formulation.pdf'
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='MainTitle',fontName='Helvetica-Bold',fontSize=21,leading=25,spaceAfter=12,textColor=colors.HexColor('#18364a')))
styles.add(ParagraphStyle(name='Sub',fontName='Helvetica',fontSize=10,leading=15,spaceAfter=14,textColor=colors.HexColor('#52616d')))
styles.add(ParagraphStyle(name='Text',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=8))
styles.add(ParagraphStyle(name='Sect',fontName='Helvetica-Bold',fontSize=12,leading=16,spaceBefore=11,spaceAfter=7,textColor=colors.HexColor('#18364a')))
styles.add(ParagraphStyle(name='SmallText',fontName='Helvetica',fontSize=8.5,leading=12,spaceAfter=6))
story=[]
def p(s,style='Text'):story.append(Paragraph(s,styles[style]))
def head(s):p(s,'Sect')
def eq(tex):
 b=io.BytesIO();math_to_image('$'+tex+'$',b,prop=FontProperties(size=13),dpi=230,format='png',color='#172a38');b.seek(0)
 im=PILImage.open(b);w,h=im.size
 obj=Image(b,width=w*72/230,height=h*72/230)
 if obj.drawWidth>475:
  scale=475/obj.drawWidth;obj.drawWidth*=scale;obj.drawHeight*=scale
 obj.hAlign='LEFT';story.extend([Spacer(1,4),obj,Spacer(1,9)])
def page():story.append(PageBreak())
def table(rows,widths):
 t=Table([[Paragraph(str(c),styles['SmallText']) for c in row] for row in rows],colWidths=widths,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf0f4')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#c2ced8'))]));story.append(t)
