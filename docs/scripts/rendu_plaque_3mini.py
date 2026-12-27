import sys, importlib; sys.path.insert(0,'.')
import cadquery as cq, numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import support_cartes as SC
from params import P; import arm
R=vtk.vtkRenderer(); R.SetBackground(.06,.07,.09); R.SetBackground2(.12,.14,.18); R.GradientBackgroundOn()
def act(s,col,op=1,tol=0.25):
    v,t=(s.val() if hasattr(s,'val') else s).tessellate(tol,0.3); V=np.array([[q.x,q.y,q.z] for q in v]); T=np.array(t)
    p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(V,deep=True)); c=vtk.vtkCellArray(); c.SetCells(len(T),numpy_to_vtkIdTypeArray(np.hstack([np.full((len(T),1),3),T]).astype(np.int64).ravel(),deep=True))
    pd=vtk.vtkPolyData(); pd.SetPoints(p); pd.SetPolys(c); n=vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35)
    m=vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort()); a=vtk.vtkActor(); a.SetMapper(m); pr=a.GetProperty(); pr.SetColor(*col); pr.SetOpacity(op); pr.SetSpecular(.3); R.AddActor(a)
box=lambda x0,x1,y0,y1,z0,z1: cq.Workplane("XY").box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
socle=importlib.import_module("socle_large_240").b
act(socle.intersect(box(-60,125,-125,125,-12,30)),(.16,.18,.22),1,0.6)
s3=SC.plaque_unique_3mini(); bb=s3.val().BoundingBox(); dz=-bb.zmin; act(s3.translate((0,0,dz)),(.86,.88,.92))
p=P(); parts,_,_=arm.actuator_dims(p,0); loc=arm.placements(p)[0]
for n,s,c in parts:
    if n.startswith(("carter","ventilo","flasque_nema")): act(cq.Workplane("XY").add(s.val().moved(loc)),(.2,.22,.26) if not n.startswith("ventilo") else (.1,.1,.1),0.55 if n.startswith("carter") else 1)
zf=dz+SC.H_FPB; act(box(88-26.5,88+26.5,-42.5,42.5,zf,zf+1.6),(.12,.37,.58))
cols=[(.3,.64,1),(.24,.86,.52),(.78,.49,1)]
for k,(cx,cy,h) in enumerate([(105,62.4,SC.H_MINI),(105,-62.4,SC.H_MINI),(SC.MINI3[0],SC.MINI3[1],SC.H_MINI3)]):
    z=dz+h; act(box(cx-12,cx+12,cy-12.5,cy+12.5,z,z+1.6),cols[k]); act(box(cx-11,cx+2,cy+7.5,cy+12,z+1.6,z+10),(.18,.48,.85)); act(box(cx+4.5,cx+11,cy+7.5,cy+12,z+1.6,z+10),(.18,.48,.85))
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(R); rw.SetSize(1500,1000); rw.SetMultiSamples(8)
cam=R.GetActiveCamera(); cam.SetFocalPoint(70,0,5); cam.SetPosition(70+150,-230,230); cam.SetViewUp(0,0,1); cam.SetViewAngle(32); R.ResetCameraClippingRange(); rw.Render()
w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update(); pw=vtk.vtkPNGWriter(); pw.SetFileName('docs/plaque3_raw.png'); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
img=plt.imread('docs/plaque3_raw.png'); fig=plt.figure(figsize=(15,10),dpi=100); ax=fig.add_axes([0,0,1,1]); ax.imshow(img); ax.axis('off')
def lab(pt,t,dx,dy,c):
    co=vtk.vtkCoordinate(); co.SetCoordinateSystemToWorld(); co.SetValue(*pt); x,y=co.GetComputedDoubleDisplayValue(R); y=1000-y
    ax.annotate(t,(x,y),(x+dx,y+dy),color=c,fontsize=14,fontweight='bold',ha='center',bbox=dict(boxstyle='round,pad=0.35',fc='#15181DE6',ec=c),arrowprops=dict(arrowstyle='-',color=c,lw=1.5))
lab((SC.MINI3[0],SC.MINI3[1],dz+SC.H_MINI3+2),"Mini 3 (J4) : nouvel emplacement\nbossages 8 mm, entre J1 et la FPB",-330,-150,'#C77DFF')
lab((105,62.4,dz+8),"Mini 1 (pince)",230,-60,'#4FA3FF'); lab((105,-62.4,dz+8),"Mini 2 (J5)",200,90,'#3DDC84')
lab((88,20,zf+1.6),"FPB-RA6T3",250,-170,'#6FB6F0'); lab((0,-33.5,40),"carter J1 (marge 1,5 mm)",-260,60,'#AEB6C2')
lab((47,21,dz+1),"nouvelles pattes M3",-120,170,'#FFB020'); lab((47,-21,dz+1),"",-220,100,'#FFB020')
ax.text(25,40,"Plaque électronique v2 : FPB + 3 SimpleFOC Mini",color='#E6E9EE',fontsize=21,fontweight='bold',va='top')
ax.text(25,80,"0 collision avec le socle, le berceau et J1 · 2 mm sous le ventilateur de J1",color='#8A93A0',fontsize=13,va='top')
fig.savefig('docs/plaque_3mini.png',facecolor='#101215')
