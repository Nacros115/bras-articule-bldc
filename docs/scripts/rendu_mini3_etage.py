import sys; sys.path.insert(0,'.')
import cadquery as cq, numpy as np, vtk, math
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import support_cartes as SC
R=vtk.vtkRenderer(); R.SetBackground(.06,.07,.09); R.SetBackground2(.12,.14,.18); R.GradientBackgroundOn()
def act(s,col,op=1):
    v,t=(s.val() if hasattr(s,'val') else s).tessellate(0.1,0.2); V=np.array([[q.x,q.y,q.z] for q in v]); T=np.array(t)
    p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(V,deep=True)); c=vtk.vtkCellArray(); c.SetCells(len(T),numpy_to_vtkIdTypeArray(np.hstack([np.full((len(T),1),3),T]).astype(np.int64).ravel(),deep=True))
    pd=vtk.vtkPolyData(); pd.SetPoints(p); pd.SetPolys(c); n=vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35)
    m=vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort()); a=vtk.vtkActor(); a.SetMapper(m); pr=a.GetProperty(); pr.SetColor(*col); pr.SetOpacity(op); pr.SetSpecular(.3); R.AddActor(a)
box=lambda x0,x1,y0,y1,z0,z1: cq.Workplane("XY").box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
pl=SC.plaque_unique(); bb=pl.val().BoundingBox(); pl=pl.translate((0,0,-bb.zmin))
cx,cy=105,-62.4
pl=pl.intersect(box(cx-30,cx+30,cy-30,cy+30,-1,30)); act(pl,(.85,.87,.9))
H=[(cx+sx*10.4775,cy+sy*9.9695) for sx in (-1,1) for sy in (-1,1)]
def mini(z,col):
    b=box(cx-12,cx+12,cy-12.5,cy+12.5,z,z+1.6)
    for x,y in H: b=b.cut(cq.Workplane("XY").circle(1).extrude(3).translate((x,y,z-0.5)))
    act(b,col); act(box(cx-3,cx+3,cy-3,cy+3,z+1.6,z+2.6),(.1,.1,.1))
    act(box(cx-11,cx+2,cy+7.5,cy+12,z+1.6,z+10),(.18,.48,.85)); act(box(cx+4.5,cx+11,cy+7.5,cy+12,z+1.6,z+10),(.18,.48,.85))
z2=3+6; mini(z2,(.24,.86,.52)); 
for x,y in H:
    act(cq.Workplane("XY").circle(2.75).circle(1.2).extrude(14).translate((x,y,z2+1.6)),(1,.69,.13))
    act(cq.Workplane("XY").circle(1).extrude(27).translate((x,y,z2-4)),(.75,.77,.8)); act(cq.Workplane("XY").circle(1.9).extrude(1.3).translate((x,y,z2+1.6+14+1.6)),(.6,.62,.66))
mini(z2+1.6+14,(.78,.49,1))
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(R); rw.SetSize(1200,900); rw.SetMultiSamples(8)
cam=R.GetActiveCamera(); cam.SetFocalPoint(cx,cy,14); cam.SetPosition(cx+90,cy-95,75); cam.SetViewUp(0,0,1); R.ResetCameraClippingRange(); rw.Render()
w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update(); pw=vtk.vtkPNGWriter(); pw.SetFileName('docs/stack_raw.png'); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
img=plt.imread('docs/stack_raw.png'); fig=plt.figure(figsize=(12,9),dpi=100); ax=fig.add_axes([0,0,1,1]); ax.imshow(img); ax.axis('off')
def lab(p,t,dx,dy,c):
    co=vtk.vtkCoordinate(); co.SetCoordinateSystemToWorld(); co.SetValue(*p); x,y=co.GetComputedDoubleDisplayValue(R); y=900-y
    ax.annotate(t,(x,y),(x+dx,y+dy),color=c,fontsize=14,fontweight='bold',ha='center',bbox=dict(boxstyle='round,pad=0.35',fc='#15181DE6',ec=c),arrowprops=dict(arrowstyle='-',color=c,lw=1.5))
lab((cx,cy+12,z2+1.6+14+1.6),"Mini 3 (J4) en haut",-260,-120,'#C77DFF')
lab((H[0][0],H[0][1],z2+9),"4 entretoises 14 mm (imprimées)",-200,60,'#FFB020')
lab((cx,cy-12,z2+1),"Mini 2 (J5) sur la plaque",250,150,'#3DDC84')
lab((H[2][0],H[2][1],z2+18.5),"vis M2 × 25 à travers les 2 cartes",230,-160,'#C9D2DE')
ax.text(20,40,"Mini 3 en étage au-dessus du Mini 2",color='#E6E9EE',fontsize=20,fontweight='bold',va='top')
fig.savefig('docs/mini3_etage.png',facecolor='#101215')
