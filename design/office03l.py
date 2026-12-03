"""Build and photograph the 03N.2 lease. Coordinates are the printed 03N.2 plan units."""
from pathlib import Path
from tempfile import gettempdir
import bpy, json, math, sys, random
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'design'))
lib={'__file__':str(root/'design/render.py')}
exec((root/'design/render.py').read_text().split('\nargs=sys.argv')[0],lib)
from surfaces import strip_for_glb
box,rod,mat,setup,light,camera=[lib[n] for n in ['box','rod','mat','setup','light','camera']]
lib['colours'].update({'lobbyMarble':'978c80','barMarble':'323c34'})
sc=setup('interior')
rng=random.Random(301)
def xy(x,y): return (x-644)/30,(197-y)/30
def part(n,x,y,w,d,z,h,m,bevel=.015):
    return box(n,*xy(x,y),z,w/30,d/30,h,m,bevel)
def bar(n,x,y,z,xx,yy,zz,r,m):
    return rod(n,(*xy(x,y),z),(*xy(xx,yy),zz),r,m,20)
def disk(n,x,y,z,r,h,m):
    return bar(n,x,y,z,x,y,z+h,r/30,m)
solids=[]
def solid(x,y,w,d):
    X,Y=xy(x,y)
    solids.append([X-w/60,-Y-d/60,X+w/60,-Y+d/60])
def slab(n,x,y,w,d,z,h,m,bevel=.015):
    solid(x,y,w,d)
    return part(n,x,y,w,d,z,h,m,bevel)
def strip(n,x,y,X,Y,z,h,t,m):
    return part(n,(x+X)/2,(y+Y)/2,abs(x-X)+t,abs(y-Y)+t,z,h,m,.004)
# A template is bevelled once and instanced for all repeated furniture.
templates={}
def furniture(key,x,y,turn,make):
    if key not in templates:
        before=set(sc.objects);make()
        items=list(set(sc.objects)-before)
        bpy.ops.object.select_all(action='DESELECT')
        for o in items:o.select_set(True)
        bpy.context.view_layer.objects.active=items[0]
        bpy.ops.object.convert(target='MESH')
        templates[key]=[(o.data,o.matrix_world.copy(),o.name) for o in items]
        for o in items:bpy.data.objects.remove(o,do_unlink=True)
    pose=Matrix.Translation((*xy(x,y),0)) @ Matrix.Rotation(math.radians(turn),4,'Z')
    for mesh,mx,name in templates[key]:
        o=bpy.data.objects.new(name,mesh);sc.collection.objects.link(o);o.matrix_world=pose@mx
def seat(x,y,angle=0):
    furniture('tub',x,y,angle,lambda:lib['conference_chair'](0,0,1))
    solid(x,y,14,13)
def table(x,y,w,d,h=.75,top='oak'):
    slab('Table top',x,y,w,d,h-.052,.052,top,.024)
    for side in (-1,1):part('Trestle',x+side*w*.32,y,max(2,w*.065),d*.66,.026,h-.08,'wood')
    part('Stretcher',x,y,w*.68,1.3,.28,.05,'bronze')
# Slabs follow the actual mirrored footprint.
for x,y,w,d in [(644,196.5,1200,269),(139,359.5,190,57)]:
    part('Floor',x,y,w,d,-.14,.14,'lobbyMarble',.003)
    part('Roof ceiling',x,y,w,d,3.21,.12,'white',.001)
for x,y,w,d in [(111,154,131,181),(111,317,131,139),(1164,269,156,120),(1164,134,156,141),(1016,97,132,65)]:
    part('Room floor',x,y,w,d,.001,.012,'oak' if x!=1016 else 'carpet')
# Each span is drawn only once. Open doors leave the clear width on the plan.
def wall(x,y,X,Y,style='white'):
    L=math.hypot(X-x,Y-y); horizontal=y==Y
    solid((x+X)/2,(y+Y)/2,abs(X-x)+3,abs(Y-y)+3)
    if style not in ('window','glass'):
        strip('Partition',x,y,X,Y,0,3.21,3,style)
        strip('Skirting',x,y,X,Y,.014,.09,3.45,'bronze')
        return
    base=.105 if style=='window' else .055
    strip('Sill',x,y,X,Y,0,base,2.5,'bronze')
    strip('Glazing',x,y,X,Y,base,3.10-base,.42,'glass')
    strip('Header',x,y,X,Y,3.10,.11,2.4,'bronze')
    n=max(1,round(L/44))
    for i in range(n+1):
        t=i/n;part('Frame',x+(X-x)*t,y+(Y-y)*t,1.1,1.1,base,3.10-base,'bronze',.002)
    # Independently sized roller modules, with the fabric on the occupied side.
    offset=1.6 if ((horizontal and y==62) or (not horizontal and x==44)) else -1.6
    for i in range(n):
        t=(i+.5)/n;cx=x+(X-x)*t;cy=y+(Y-y)*t
        if horizontal:cy+=offset
        else:cx+=offset
        length=L/n-.6
        bw,bd=(length,1.8) if horizontal else (1.8,length)
        part('Roller cassette',cx,cy,bw,bd,2.97,.12,'bronze',.014)
        # Every textile starts at 2.97 m. The viewer extends each bank about this datum.
        private=(horizontal and y==132 and x>=948) or (not horizontal and x==948) or (horizontal and y==62 and 948<=cx<1084)
        tea_window=style=='window' and ((y==Y==62 and x>=1084) or (x==X==1244 and Y<=207))
        clear_north=style=='window' and y==Y==62 and (598.5<cx<717.5 or 831<cx<948)
        drop=.08 if tea_window or clear_north else (1.75 if private else (.66 if style=='window' else .24))
        finish='blue' if private else 'linen'
        part('Blind panel',cx,cy,length if horizontal else .22,.22 if horizontal else length,2.97-drop,drop,finish,0)
        part('Blind hem',cx,cy,length if horizontal else .50,.50 if horizontal else length,2.97-drop,.018,'bronze',.003)
def span(a,b,c,horiz,holes=(),windows=(),finish='white'):
    cuts=sorted({a,b,*[v for s in (*holes,*windows) for v in s if a<=v<=b]})
    for u,v in zip(cuts,cuts[1:]):
        mid=(u+v)/2
        if any(l<=mid<=r for l,r in holes):continue
        style='window' if any(l<=mid<=r for l,r in windows) else finish
        wall(u,c,v,c,style) if horiz else wall(c,u,c,v,style)
# Split shared glazing at room corners and at structural piers. All external
# north, west and east office facades are glazed. The common corridor ends at solid walls.
arrival=json.loads((root/'design/arrival.json').read_text())
registration=arrival['registration'];core=arrival['core']
sx,sy=registration['sourceNorthWest'];mx,my=registration['modelNorthWest']
def ax(x):
    return mx+(x-sx)*(registration['modelNorthEast'][0]-mx)/(registration['sourceNorthEast'][0]-sx)
def ay(y):
    return my+(y-sy)*(registration['modelOfficeSouth']-my)/(registration['sourceOfficeSouth']-sy)
west,east=ax(core['westFace']),ax(core['eastFace'])
mouth,end=ay(core['northEnd']),ay(core['southEnd'])
axis=(west+east)/2
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
straight='--straight' in args
if straight and set(args)-{'--straight','--photos','--images-only'}:
    raise ValueError('Straight layout supports --photos and --images-only')
entry_x=axis if straight else 657
desk_width=122
stock_west=entry_x-desk_width/2 if straight else 598.5
stock_east=entry_x+desk_width/2 if straight else 717.5
north_piers=(57,361,644,928,1231)
north_cuts=[44,178,566,644,stock_west,stock_east,948,1084,1244] if straight else [44,178,598.5,717.5,831,948,1084,1244]
for u,v in zip(north_cuts,north_cuts[1:]):
    span(u,v,62,True,holes=[(x-13,x+13) for x in north_piers],finish='window')
wall(44,92,44,246,'window');wall(44,246,44,388,'window')
wall(1244,92,1244,207,'window');wall(1244,207,1244,331,'window')
span(234,1244,331,True,holes=[(entry_x-34,entry_x+34)])
# The door hardware and clear glazing are batched by leaf for the interactive hinges.
entry_hinges={'EntryLeft':entry_x-31.1,'EntryRight':entry_x+31.1}
for x in (entry_x-31.85,entry_x+31.85):
    slab('Entrance jamb',x,331,1.3,2.4,0,3.21,'bronze')
part('Entrance head',entry_x,331,64.7,2.4,2.405,.052,'bronze')
part('Glazing entrance transom',entry_x,331,62.6,.45,2.457,.70,'glass')
part('Entrance transom cap',entry_x,331,64.7,2.4,3.157,.053,'bronze')
for name,hinge in entry_hinges.items():
    direction=1 if hinge<entry_x else -1
    width=abs(entry_x-hinge)-.16
    cx=hinge+direction*width/2
    part(name+' pane',cx,331,width,.40,.026,2.36,'glass',.002)
    for edge in (hinge+direction*.4,hinge+direction*(width-.4)):
        part(name+' edge',edge,331,.8,.78,.026,2.36,'bronze',.004)
    for z in (.026,2.349):
        part(name+' rail',cx,331,width,.8,z,.037,'bronze',.003)
    # Paired satin bands make the closed glass legible from either side.
    for z,h in ((1.28,.023),(1.33,.009)):
        part(name+' glass marking',cx,331,width-.9,.43,z,h,'c9c9b9',.001)
    handle_x=hinge+direction*(width-3.4)
    for side in (-1,1):
        handle_y=331+side*2.45
        bar(name+' pull',handle_x,handle_y,.83,handle_x,handle_y,1.43,.014,'bronze')
        for z in (.89,1.37):
            bar(name+' mount',handle_x,331,z,handle_x,handle_y,z,.011,'bronze')
wall(44,388,234,388);wall(234,331,234,388)
span(62,388,178,False,holes=[(158,188),(273,303)],finish='glass')
wall(44,246,178,246)
span(62,132,stock_west,False,holes=[(99,127)],finish='wood')
wall(stock_west,132,stock_east,132,'wood')
wall(stock_east,62,stock_east,132,'wood')
if straight:
    # Staff alcove between the pantry and storage opens directly to the lobby.
    wall(566,62,566,132,'glass')
    wall(644,62,644,132)
    part('StockPocket',stock_west-.85,113,1.0,27.85,0,2.42,'wood',.003)
    service_fronts=[(566,644,593),(stock_east,948,841),(948,1084,963)]
else:
    wall(831,62,831,132)
    service_fronts=[(717.5,831,740),(831,948,876.5),(948,1084,963)]
wall(948,62,948,132)
for a,b,door in service_fronts:
    span(a,b,132,True,holes=[(door,door+26)],finish='glass')
# The northern section separates two rooms. The southern section fronts the public lobby.
wall(1084,62,1084,132)
span(132,331,1084,False,holes=[(172,198),(221,247)],finish='glass')
wall(1084,207,1244,207)
for px in north_piers:slab('Original pier',px,77,26,30,0,3.21,'honed')
for x,y,side in [(178,173,'v'),(178,288,'v'),(stock_west,113,'v'),(1084,185,'v'),(1084,234,'v')]+[(door+13,132,'h') for _,_,door in service_fronts]:
    if straight and x==stock_west:
        part('Flush timber overpanel',x,113,3,28,2.424,.786,'wood',.003)
        continue
    half=14 if x==stock_west else 13
    for k in [-1,1]:
        part('Portal jamb',x+(half*k if side=='h' else 0),y+(half*k if side=='v' else 0),1.1,1.1,0,2.42,'bronze')
    strip('Doorhead',x-(half if side=='h' else 0),y-(half if side=='v' else 0),x+(half if side=='h' else 0),y+(half if side=='v' else 0),2.42,.065,1.5,'bronze')
    if x==stock_west:part('Solid transom',x,y,2,28,2.485,.725,'wood')
    else:part('Glazing transom',x,y,26 if side=='h' else .42,26 if side=='v' else .42,2.485,.725,'glass',0)
# Register the building core to the full-floor drawing, independently of the mirrored lease step.
for x,y,w,d in [(739,(331+mouth)/2,1010,mouth-331),(axis,(mouth+end)/2,east-west,end-mouth)]:
    part('Common stone paving',x,y,w,d,-.14,.14,'honed',.002)
    part('Roof common hallway',x,y,w,d,3.21,.12,'cream',.002)
wall(1244,331,1244,mouth)
wall(234,mouth,west,mouth,'honed');wall(east,mouth,1244,mouth,'honed')
wall(west,mouth,west,end,'honed');wall(east,mouth,east,end,'honed')
# The original hall continues south into another common passage. Limit walking to the drawn portion.
solid(axis,end+1,east-west,2)
for j,(start,stop) in enumerate(core['carBays']):
    cy=ay((start+stop)/2)
    for face,side in [(west,1),(east,-1)]:
        x=face+side*2
        part('Lift reveal',x,cy,1.5,45,0,2.37,'bronze')
        for k in (-1,1):
            part('Brushed lift door',x+side*1.0,cy+k*9.65,.35,19.05,.015,2.235,'steel')
        part('Lift indicator',x+side*1.0,cy,1.0,9,2.42,.105,'frame')
        part('Lift floor light',x+side*1.6,cy,.25,2.6,2.45,.035,'warm')
        part('Call station',x+side*1.1,cy+26,.55,2.7,.95,.26,'bronze')
        disk('Roof lift downlight',face+side*12,cy,3.17,2.1,.035,'warm')
for yy in (mouth+12,mouth+87,mouth+166,mouth+245):
    part('Roof hall light',axis,yy,east-west-10,1.5,3.16,.04,'warm')
for xx in range(275,1244,74):
    disk('Roof corridor downlight',xx,(331+mouth)/2,3.16,2.2,.04,'warm')
corridor_sign_x=entry_x+93 if straight else axis
part('Corridor sign timber facing',corridor_sign_x,332.8,103,.6,.10,3.10,'wood',.007)
# Raised company lettering is centered on the panel facing the lift hall.
def sign_text(body,x,y,z,size,max_width=2.02,finish='white',depth=.002,name='Company sign lettering'):
    curve=bpy.data.curves.new('Lobby lettering','FONT')
    curve.body=body;curve.align_x='CENTER';curve.align_y='CENTER';curve.size=size
    curve.font=bpy.data.fonts.load('/System/Library/Fonts/Hiragino Sans GB.ttc',check_existing=True)
    curve.extrude=depth;curve.resolution_u=5
    ob=bpy.data.objects.new(name,curve);sc.collection.objects.link(ob)
    ob.location=(*xy(x,y),z);ob.rotation_euler.x=math.pi/2;curve.materials.append(mat(finish))
    bpy.context.view_layer.update()
    if ob.dimensions.x>max_width:
        curve.size*=max_width/ob.dimensions.x
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.object.convert(target='MESH')
# Back-facing LEDs illuminate the timber through a 35 mm standoff.
backlight=mat('ffcf89')
shader=backlight.node_tree.nodes.get('Principled BSDF')
shader.inputs['Emission Color'].default_value=(1,.66,.32,1)
shader.inputs['Emission Strength'].default_value=8
for label,x,surface_y in [('Reception',entry_x,133.5),('Corridor',corridor_sign_x,333.1)]:
    sign_text(arrival['sign'],x,surface_y+1.1,2.00,.74,2.60,'ffcf89',.004)
    sign_text(arrival['sign'],x,surface_y+1.75,2.00,.74,2.60,'dfc7a2',.014,label+' name face')
# Wide-format stone slab joints are staggered on alternate rows.
for j in range(7):
    yy=62+j*40
    part('Stone joint',644,yy,1199,.045,.001,.001,'80796d',0)
    for xx in range(70+(j%2)*29,1240,63):
        part('Stone joint',xx,yy+min(40,331-yy)/2,.045,min(40,331-yy),.001,.001,'80796d',0)
# Main office, desks face their shared spine; one full-scale workstation per person.
for cx in (280,393,493):
    first=110
    # Continue the paired desktops up to the north glazing. Seating stays south of the pier.
    for sign in (-1,1):
        x=cx+sign*9
        part('Window end extension',x,78,17.7,28,.73,.06,'oak')
        part('End support',x,65.8,15,1.8,.025,.705,'steel')
        solid(x,78,17.7,28)
    for row in range(5):
        y=first+row*36
        for sign in [-1,1]:
            x=cx+sign*9
            furniture('office',x,y,-90 if sign<0 else 90,lambda:lib['furnish_desk'](0,0,1.19,.59,chair_offset=.64))
            solid(x,y,18,35);solid(cx+sign*28.2,y,16,16)
# Executive workstations have an inset pedestal, recessed modesty panel and a clear central knee bay.
def executive_desk(x,y,w,d,staff_side):
    part('Executive walnut top',x,y,w,d,.725,.063,'wood',.039)
    part('Desktop writing inset',x,y+staff_side*1.6,w*.47,d*.63,.788,.004,'green',.025)
    solid(x,y,w,d)
    outer=x-w/2+3
    part('Desk return end',outer,y,2.3,d-4,.035,.69,'wood')
    cabinet_x=x+w/2-10.5
    part('Executive drawer bank',cabinet_x,y,17,d-5,.08,.64,'oak')
    part('Pedestal foot',cabinet_x,y,15,d-7,.015,.065,'bronze')
    for level in range(3):
        z=.11+level*.193
        part('Executive drawer face',cabinet_x,y+staff_side*(d/2-2.5),16.6,.4,z,.181,'wood')
        part('Inset handle',cabinet_x,y+staff_side*(d/2-2.15),5,.3,z+.13,.018,'bronze')
    part('Inset modesty panel',x,y-staff_side*(d/2-3),w-7,1.4,.26,.44,'oak')
    part('Display foot',x,y-staff_side*5.5,8,4.3,.791,.018,'steel')
    part('Display stem',x,y-staff_side*6,.9,1.2,.809,.13,'bronze')
    part('Monitor body',x,y-staff_side*6,20,.95,.93,.365,'frame')
    part('LCD',x,y-staff_side*5.45,19.5,.13,.941,.345,'screen')
    part('Executive keyboard',x,y+staff_side*4.2,12,4.3,.793,.018,'steel')
    part('Wireless mouse',x+9,y+staff_side*4,1.9,3,.793,.021,'frame')
    cy=y+staff_side*(d/2+11)
    furniture('executive task chair',x,cy,180 if staff_side<0 else 0,lambda:lib['chair'](0,0,1,'green'))
    part('High upholstered back',x,cy+staff_side*6.35,14.1,2.9,.73,.44,'green',.065)
    solid(x,cy,15.5,15.5)
executive_desk(102,125,78,31.5,-1)
executive_desk(96,332,72,30,1)
for x in (80,112):seat(x,301,180)
for x in (85,119):seat(x,155)
# Separate conversation setting in the larger office. Across the table, the tub chair faces the settee.
furniture('director settee',64,195,-90,lambda:lib['sofa'](0,0,1.73,'linen',facing=1))
solid(64,195,26,52)
part('Office lounge rug',89,195,78,65,.015,.014,'rug')
lib['round_table'](*xy(92,195),.42,.40,'honed');solid(92,195,25,25)
seat(122,195,90)
def credenza(x,y,width,faces_south):
    slab('Cabinet base',x,y,width-3,10,.015,.09,'bronze')
    part('Low walnut credenza',x,y,width,12,.105,.62,'wood')
    part('Honed cabinet top',x,y,width+1,13,.725,.033,'honed')
    face=1 if faces_south else -1
    for i in range(4):
        xx=x+(i-1.5)*width/4
        part('Flush door',xx,y+face*6.1,width/4-.33,.45,.14,.55,'oak')
        part('Pull',xx,y+face*6.45,3.4,.45,.59,.022,'bronze')
    for i in range(3):
        part('Bound catalogue',x-width*.28+i*.5,y,7,5,.76+i*.025,.024,['cream','sage','sand'][i])
credenza(122,237,86,False)
credenza(134,378,57,False)
# Art is mounted on the solid south wall. The window and glazed partitions remain open.
part('Framed print',131,385.7,52,1.2,1.05,.86,'wood')
part('Print ground',131,384.9,49,.2,1.08,.80,'cream')
for px,w,h,col in [(118,7,.42,'sage'),(128,9,.25,'honed'),(142,12,.49,'rust')]:
    part('Print shape',px,384.7,w,.14,1.19,h,col)
furniture('director two settee',104,262,180,lambda:lib['sofa'](0,0,1.78,'linen',facing=1))
solid(104,262,53.4,25)
def task_lamp(x,y):
    disk('Task lamp base',x,y,.795,2.4,.035,'bronze')
    bar('Lamp arm',x,y,.82,x,y,1.09,.012,'bronze')
    bar('Lamp arm',x,y,1.09,x+3,y,1.16,.012,'bronze')
    part('Task lamp shade',x+3,y,5,2.4,1.145,.065,'bronze')
for lx,ly in [(78,124),(119,332)]:task_lamp(lx,ly)
# Bespoke bench, round table and the two sofas face south and west.
for x,y,w,turn in [(916,208.5,2.3,180),(985.5,240,1.63,90)]:
    furniture('sofa'+str(w),x,y,turn,lambda w=w:lib['sofa'](0,0,w,'linen',facing=1))
    solid(x,y,w*30 if turn==180 else 26,26 if turn==180 else w*30)
part('Lounge rug',937,230,132,81,.008,.016,'rug')
lib['round_table'](*xy(922,245),.35,.37,'honed');solid(922,245,20,20)
if straight:
    # An inward-facing group leaves the approach to reception and the desk aisles clear.
    part('West lounge rug',616,226,107,86,.008,.016,'rug')
    furniture('west lounge settee',616,197,180,lambda:lib['sofa'](0,0,2.10,'linen',facing=1))
    solid(616,197,63,26)
    for x in (593,639):seat(x,253,0)
    lib['round_table'](*xy(616,226),.39,.39,'honed');solid(616,226,23.4,23.4)
# Stone base, floating walnut counter and bronze shadow joints.
def counter(x,y,w,d,h,cap_overhang=1.4):
    slab('Recessed plinth',x,y,w-3,d-3,0,.11,'bronze')
    part('Stone monolith',x,y,w,d,.11,h-.20,'barMarble',.065)
    part('Walnut cap',x,y,w+cap_overhang,d+cap_overhang,h-.09,.09,'wood',.035)
# Open on the staff side, with a 74 cm worktop, separate visitor ledge and a lowered signing end.
rx,ry=entry_x,200
def desk_part(name,x,y,w,d,z,h,material,bevel=.015):
    return part(name,rx+x,ry+y,w,d,z,h,material,bevel)
desk_part('Reception worktop',0,0,122,25,.705,.035,'oak',.025)
solid(rx,ry,122,25)
for x in (-59.8,59.8):
    desk_part('Reception end',x,0,2.4,25,.04,.665,'wood')
desk_part('Visitor fascia',-18,12,86,2.4,.045,.968,'barMarble',.035)
desk_part('Visitor ledge',-18,9,86,9,1.013,.042,'wood',.025)
desk_part('Signing end fascia',43,12,36,2.4,.045,.66,'wood')
desk_part('Reception toe detail',0,11.6,120,.45,.07,.022,'bronze')
desk_part('File pedestal',-48,0,19,19,.055,.635,'wood')
for z in (.09,.29,.49):
    desk_part('Drawer front',-48,-9.6,18,.6,z,.18,'oak')
    desk_part('Drawer pull',-48,-10.1,5,.6,z+.12,.018,'bronze')
desk_part('Monitor foot',-12,2,8,5,.742,.022,'steel')
desk_part('Monitor arm',-12,2,1.8,1.7,.764,.16,'bronze')
desk_part('Reception monitor',-12,1.8,18,1.2,.915,.345,'frame')
desk_part('Reception display',-12,1.10,17.3,.15,.928,.318,'screen')
desk_part('Reception keyboard',-13,-7.6,13,4.8,.741,.021,'steel')
desk_part('Reception mouse',-3,-7.5,2.1,3,.741,.028,'frame')
desk_part('Signing pad',44,2,15,9,.741,.015,'sage')
desk_part('Pen',48,2,.38,5,.757,.009,'bronze')
furniture('reception task chair',rx-12,ry-22,180,lambda:lib['chair'](0,0,1,'green'))
solid(rx-12,ry-22,15,15)
# Product vitrine: a continuous run of five lit walnut bays on the south wall.
def display(x,y,w,count,high=2.48):
    slab('Display base',x,y,w,12,0,.38,'wood')
    part('Display lining',x,y+4.8,w,1.5,.38,high-.38,'honed')
    for i in range(count+1):part('Cabinet stile',x-w/2+i*w/count,y,1,12,.38,high-.38,'wood')
    for i in range(count):
        cx=x+(i+.5-count/2)*w/count
        for row in range(3):
            z=.40+.64*row
            part('Walnut shelf',cx,y,w/count-1,11,z,.035,'wood')
            part('Shelf light',cx,y-4.3,w/count-2,.4,z-.017,.016,'warm')
            for j in range(3):
                px=cx+(j-1)*w/count*.21
                col=['sage','sand','rust','linen','bronze'][(i+j+row)%5]
                h=.14+.055*((i+row+j)%4)
                if (i+j)%2:part('Carton',px,y,4.5,3.8,z+.038,h,col,.007)
                else:
                    disk('Ceramic bottle',px,y,z+.038,1.9,h,col)
                    disk('Bottle cap',px,y,z+.038+h,1.2,.038,'bronze')
        part('Light pelmet',cx,y,w/count,12,high-.06,.06,'wood')
        part('Cove',cx,y-4.5,w/count-1,.65,high-.08,.02,'warm')
display_center,display_width=(933,232) if straight else (905,280)
display(display_center,323,display_width,5)
# Keep the west rack north of the new side entrance and out of its swing.
for x,cy,length,turn in [(stock_west+8.5,88,16,-90),(stock_east-8.5,102,42,90)]:
    furniture('stock rack '+str(length),x,cy,turn,lambda:lib['shelf'](0,0,length/30,.39,4,1.76))
    solid(x,cy,11.7,length)
interview_x=881 if straight else 785
lib['round_table'](*xy(interview_x,92),.43,.69)
if straight:solid(interview_x,92,25.8,25.8)
seat(interview_x-25,92,-90);seat(interview_x+24,92,90)
pantry_w=577 if straight else 842
pantry_e=633 if straight else 937
for x,face,center,length in [(pantry_w,1,102,44),(pantry_e,-1,112,32)]:
    slab('Pantry recessed foot',x,center,15,length-2,0,.10,'bronze')
    part('Pantry case',x,center,16.4,length,.10,.75,'wood')
    part('Dry service counter',x,center,17.5,length,.85,.04,'honed')
    for i in range(3):
        cy=center+(i-1)*length/3
        part('Side cupboard door',x+face*8.3,cy,.5,length/3-.5,.13,.69,'oak')
        part('Pull',x+face*8.7,cy,.35,4.3,.73,.018,'bronze')
for z in (1.36,1.68):
    part('Cup shelf',pantry_w-2,104,9,37,z,.035,'oak')
    for y in (92,101,110,118):
        disk('Stoneware cup',pantry_w-1,y,z+.035,1.35,.085,'cream')
part('Espresso machine',pantry_w+1,89,8,10,.89,.33,'steel')
part('Coffee spout',pantry_w+5.3,89,.8,3,1.06,.06,'bronze')
part('Drip tray',pantry_w+6,89,3,6,.891,.026,'steel')
disk('Electric kettle',pantry_w,112,.892,2.9,.21,'bronze')
disk('Kettle lid',pantry_w,112,1.102,2.7,.016,'steel')
bar('Kettle handle',pantry_w,115,1.06,pantry_w,116,.95,.011,'frame')
for y in (101,107,113):disk('Dry goods canister',pantry_e+1,y,.892,1.9,.19,'cream')
part('Serving tray',pantry_e,122,10,8,.892,.027,'wood')
# Production set: camera faces east towards the desk and blackout wall.
furniture('camera',991,94,-90,lambda:lib['tripod'](0,0));solid(991,94,17,17)
table(1055,96,17,47,.88,'honed')
for yy in [75,115]:
    bar('Light stand',1015,yy,0,1015,yy,1.87,.022,'steel')
    part('Softbox',1015,yy,2,13,1.68,.37,'frame');part('Diffuser',1016.1,yy,.3,12,1.70,.33,'white')
# Boardroom with eight seats, media wall and suspended blade.
table(1168,266,72,28,.76)
for xx in [1144,1168,1192]:
    seat(xx,243,180);seat(xx,289)
seat(1121,266,-90);seat(1215,266,90)
part('Screen surround',1168,328,69,1.5,1.02,1.28,'frame')
part('Display glass',1168,327,66,.5,1.05,1.22,'displayGlass')
# Chinese host tea service. Guests sit south of the table; bar stools look east.
table(1136,102,65,23,.74)
seat(1136,79,180)
for x in [1114,1136,1158]:seat(x,125)
part('Tea tray',1136,99,30,8,.744,.027,'wood')
def vessel(n,x,y,z,profile,finish):
    verts=[];faces=[];steps=36
    for r,h in profile:
        for i in range(steps):
            a=i*math.tau/steps;verts.append((r*math.cos(a),r*math.sin(a),h))
    for j in range(len(profile)-1):
        for i in range(steps):
            a=j*steps+i;b=j*steps+(i+1)%steps;faces.append((a,b,b+steps,a+steps))
    m=bpy.data.meshes.new(n);m.from_pydata(verts,[],faces);m.update()
    obj=bpy.data.objects.new(n,m);sc.collection.objects.link(obj);obj.location=(*xy(x,y),z);m.materials.append(mat(finish))
    for f in m.polygons:f.use_smooth=True
for x in [1129,1136,1143]:vessel('Porcelain cup',x,105,.742,[(.021,0),(.034,.04),(.032,.043),(.017,.008)],'white')
vessel('Gaiwan',1133,98,.772,[(.032,0),(.062,.072),(.064,.078),(.055,.079),(.03,.085),(.016,.091),(.019,.107),(.005,.109)],'white')
counter(1210,152,19,71,1.04)
for yy in [139,165]:
    disk('Stool seat',1189,yy,.71,6,.07,'rust');disk('Stool column',1189,yy,.045,1.1,.67,'bronze');disk('Stool foot',1189,yy,.015,4.5,.03,'bronze');solid(1189,yy,11,11)
# Full-height collection cabinet, offset from the bar end so both faces are accessible.
wx,wy=1162,198.6
solid(wx,wy,68,13)
part('Wine cabinet back',wx,204.5,68,1.2,.05,2.15,'wood')
for x in (wx-33.3,wx,wx+33.3):
    part('Wine cabinet stile',x,wy,1.4,13,.05,2.15,'wood')
for z in (.06,.55,1.01,1.48,2.16):
    part('Wine shelf',wx,wy,68,13,z,.04,'oak')
for x in (wx-16.5,wx+16.5):
    part('Wine cabinet base door',x,192.1,32.2,.6,.12,.39,'wood')
    part('Cabinet pull',x,191.7,5,.35,.43,.018,'bronze')
for z in (.59,1.05,1.52):
    for j in range(6):
        bx=wx-26+10.4*j
        vessel('Wine bottle',bx,198,z,[(.038,0),(.042,.015),(.042,.19),(.025,.216),(.014,.233),(.014,.296),(.016,.297),(.016,.312),(.001,.314)],'334737' if j%2 else '493735')
        disk('Bottle label',bx,198,z+.055,1.29,.088,'cream' if j%3 else 'sand')
        disk('Wine capsule',bx,198,z+.276,.50,.036,'rust' if j%2 else 'bronze')
for z in (1.465,2.148):
    part('Cabinet light',wx,193.5,64,.5,z,.009,'warm')
def palm(x,y,height):
    vessel('Thrown planter',x,y,0,[(.17,0),(.24,.07),(.27,.41),(.25,.45),(.21,.45)],'honed')
    for k in range(3):
        tx=x+(k-1)*2;ty=y+(k%2)*3;top=height*(1-k*.15)
        bar('Palm stem',x,y,.24,tx,ty,top-.28,.026,'wood')
        for i in range(24):
            ang=i*2.399+k;length=.34+rng.random()*.43;wid=.024+rng.random()*.021
            verts=[];faces=[]
            for j in range(9):
                t=j/8;distance=t*length;width=wid*math.sin(math.pi*t)
                for side in [-1,0,1]:
                    verts.append((distance*math.cos(ang)-side*width*math.sin(ang),distance*math.sin(ang)+side*width*math.cos(ang),(top-.28)+(.35+.5*(i%4)/3)*t-.66*t*t+(1-abs(side))*width*.45))
                if j:
                    for p in [0,1]:
                        v=j*3+p;faces.append((v-3,v-2,v+1,v))
            mesh=bpy.data.meshes.new('Lanceolate leaf');mesh.from_pydata(verts,[],faces)
            o=bpy.data.objects.new('Foliage',mesh);sc.collection.objects.link(o);o.location=(*xy(tx,ty),0);mesh.materials.append(mat(['48563a','637849','778952'][i%3]))
palm(rx+69.3,200,1.70);solid(rx+69.3,200,16.2,16.2)
palm(156,86,1.5)
vessel('Yixing pot',1142,98,.772,[(.029,0),(.068,.018),(.080,.056),(.057,.10),(.048,.106),(.053,.113),(.018,.124),(.012,.139),(.002,.142)],'8c4d38')
bar('Pot spout',1143,98,.826,1146,98,.894,.016,'8c4d38')
for a in range(12):
    u,v=a*math.pi/12,(a+1)*math.pi/12
    bar('Pot handle',1140-1.7*math.sin(u),98,.838+.036*math.cos(u),1140-1.7*math.sin(v),98,.838+.036*math.cos(v),.006,'8c4d38')
vessel('Tea pitcher',1125,98,.772,[(.026,0),(.042,.023),(.039,.081),(.046,.091),(.042,.093),(.029,.024)],'a5b2a2')
for x,y,h,m in [(921,246,.426,'695e46'),(921.4,246,.452,'ded4be')]:
    part('Catalogue',x,y,6,4.4,h,.022,m,.004)
vessel('Glazed bud vase',926,241,.429,[(.039,0),(.053,.028),(.049,.105),(.021,.139),(.022,.174),(.017,.175)],'b8c9b6')
for i in range(5):bar('Flower stem',926,241,.55,925+i*.7,242+(i%2)*1.6,.69+.04*i,.0028,'6f7954')
for i in range(5):
    cx=display_center+(i-2)*display_width/5
    for row in range(3):
        for j in range(3):
            px=cx+(j-1)*display_width/5*.21;z=.438+.64*row
            part('Paper label',px,321.06,2.65,.10,z+.037,.065,'dccdb9',.001)
            part('Label print',px,320.99,1.6,.08,z+.073,.007,'56493d',0)
            if (i+j)%2==0:
                top=z+.14+.055*((i+row+j)%4)+.038
                disk('Bottle neck',px,323,top,.55,.032,'bronze')
                part('Pump',px+.5,323,1.9,.52,top+.029,.012,'bronze',.003)
# Slim freestanding acoustic screen is part of the equipment, set off the glass.
for i in range(8):part('Portable acoustic slat',1073,81+i*4,1.0,2.6,.32,1.9,'green')
for px,py,sz,finish in [(1054,86,.18,'sage'),(1053,94,.26,'rust'),(1057,100,.22,'cream')]:
    disk('Studio sample',px,py,.885,2.1,sz,finish)
# Suspended discs and restrained coves give the guest suite a consistent ceiling.
for x,y,r,z in [(917,228,22,2.93),(1136,102,11,2.52),(interview_x-3,94,8,2.52)]:
    disk('Roof bronze drum',x,y,z,r,.095,'bronze')
    disk('Roof opal lens',x,y,z-.016,r-.65,.019,'warm')
    bar('Roof cable',x,y,z+.08,x,y,3.20,.009,'bronze')
for x,y,w,d in [(display_center,311,display_width-4,1.3),(1168,266,56,1.5),(rx,200,85,1.5),(1210,152,1.6,70),(280,171,1.5,182),(393,171,1.5,182),(493,171,1.5,182)]:
    part('Roof light housing',x,y,w+1,d+1,2.82,.07,'bronze')
    part('Roof light lens',x,y,w,d,2.809,.015,'warm')
    for s in [-.38,.38]:bar('Roof cable',x+s*w,y+s*d,2.89,x+s*w,y+s*d,3.21,.008,'bronze')
for xx in range(120,1230,90):
    for yy in [151,296]:
        disk('Roof downlight',xx,yy,3.185,2.1,.022,'bronze');disk('Roof lens',xx,yy,3.179,1.48,.01,'warm')
# Group static geometry by finish and visibility, preserving the measured UVs.
glass=mat('glass');bs=glass.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.82,.9,.91,1);bs.inputs['Roughness'].default_value=.075
bs.inputs['Transmission Weight'].default_value=1;bs.inputs['IOR'].default_value=1.46
bpy.context.view_layer.update()
groups={}
for o in list(sc.objects):
    if o.type!='MESH':continue
    layer='Roof' if o.name.startswith('Roof') else ('Glass' if o.name.startswith('Glazing') else 'Interior')
    if o.name=='StockPocket':layer='StockPocket'
    if o.name.startswith(('EntryLeft ','EntryRight ')):layer=o.name.split(' ',1)[0]
    if o.name.startswith(('Reception name face','Corridor name face')):layer=o.name.split(' ',1)[0]+'Name'
    if o.name.startswith('Blind '):
        # Batch equal initial drops so the same top pivot drives fabric and hem.
        drop=round((2.97-(o.location.z-o.dimensions.z/2))*100)
        layer=f'Blind{drop}'
    key=(layer,o.data.materials[0].name);groups.setdefault(key,[]).append(o)
bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=next(iter(sc.objects))
bpy.ops.object.convert(target='MESH')
for (layer,m),objs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    objs[0].name=f'{layer}_{m}'
world=sc.world.node_tree
sky=world.nodes.new('ShaderNodeTexEnvironment')
sky.image=bpy.data.images.load(str(root/'assets/materials/rooftop.hdr'))
coord=world.nodes.new('ShaderNodeTexCoord');mapping=world.nodes.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value[2]=-1.5
world.links.new(coord.outputs['Generated'],mapping.inputs['Vector']);world.links.new(mapping.outputs['Vector'],sky.inputs['Vector'])
world.links.new(sky.outputs['Color'],world.nodes.get('Background').inputs[0]);world.nodes.get('Background').inputs[1].default_value=.8
for x,y,pwr,sz in [(925,229,220,3.2),(902,295,180,2.5),(rx,200,210,2.8),(1136,102,100,1.4),(1210,152,70,1.2),(1168,266,160,2),(interview_x-5,93,60,.9),(1012,90,95,1),(310,185,240,3),(510,185,240,3),(112,145,110,2),(112,285,120,2)]:
    light('Soft ceiling bounce',(*xy(x,y),3.12),(*xy(x,y),.55),pwr,sz,(1,.84,.67))
for x in [790,843,902,960,1016]:
    light('Display wash',(*xy(x,296),2.72),(*xy(x,326),1.24),52,1.2,(1,.77,.53))
for xx,yy,watts in [(axis,mouth+75,135),(axis,end-70,155),(axis,363,95),(655,365,75),(460,365,65),(1000,365,70)]:
    light('Common area light',(*xy(xx,yy),3.08),(*xy(xx,yy),.4),watts,2,(1,.88,.74))
# Real diffuse daylight through each exterior window.
for x in [201,501,786,1095]:
    light('Daylight',(*xy(x,60),2.35),(*xy(x+18,191),.55),470,3.8,(.79,.88,1))
for obj in sc.objects:
    if obj.type=='LIGHT':
        obj.visible_glossy=False;obj.visible_transmission=False
        if obj.name.startswith('Daylight'):obj.visible_camera=False
def photo(name,at,target,lens):
    camera(sc,(*xy(*at[:2]),at[2]),(*xy(*target[:2]),target[2]),lens=lens)
    sc.render.filepath=str(root/f'assets/{name}.jpg');bpy.ops.render.render(write_still=True)
assets=root/'assets'
model_prefix='03n-straight' if straight else '03l'
# Save a private build cache for quick material or camera review passes.
if '--cache' in args:bpy.ops.wm.save_as_mainfile(filepath=str(Path(gettempdir())/'office-03l-render.blend'))
if straight and '--photos' in args:
    sc.cycles.samples=24;sc.render.resolution_x=1280;sc.render.resolution_y=800
    photo('03n-straight-reception',(entry_x-14,308,1.60),(entry_x-28,168,1.31),22)
if not straight and '--photos' in args:
    sc.cycles.samples=32;sc.cycles.adaptive_threshold=.045
    sc.render.resolution_x=1440;sc.render.resolution_y=900
    sc.cycles.samples=48;sc.render.resolution_x=1600;sc.render.resolution_y=1000
    photo('03l-lounge',(781,286,1.53),(1028,201,1.28),23)
    sc.cycles.samples=32;sc.render.resolution_x=1440;sc.render.resolution_y=900
    photo('03n-reception',(707,313,1.56),(665,194,1.06),20)
    photo('03n-director',(164,217,1.53),(89,151,1.06),22)
    photo('03l-tea',(1097,73,1.55),(1180,150,1.12),18)
if not straight and ('--entrance' in args or '--photos' in args):
    sc.cycles.samples=32;sc.render.resolution_x=1440;sc.render.resolution_y=900
    photo('03n-entrance',(699,379,1.50),(656,331,1.37),18)
if '--service' in args:
    sc.cycles.samples=32;sc.render.resolution_x=1440;sc.render.resolution_y=900
    photo('03n-reception',(707,313,1.56),(665,194,1.06),20)
if not straight and ('--arrival' in args or '--photos' in args or '--entrance' in args):
    sc.cycles.samples=28;sc.render.resolution_x=1440;sc.render.resolution_y=900
    photo('03n-arrival',(axis+2,mouth+84,1.58),(axis,333,1.70),25)
if not straight and ('--arrival' in args or '--photos' in args):
    photo('03n-director-two',(157,362,1.53),(100,287,1.04),20)
if '--panoramas' in args:
    sc.cycles.samples=20;sc.cycles.adaptive_threshold=.055
    sc.render.resolution_x=4096;sc.render.resolution_y=2048
    for name,position,aim in [('lounge',(842,278),(997,204)),('tea',(1100,150),(1182,137))]:
        camera(sc,(*xy(*position),1.53),(*xy(*aim),1.53))
        sc.camera.data.type='PANO';sc.camera.data.panorama_type='EQUIRECTANGULAR'
        sc.render.filepath=str(root/f'assets/03l-pano-{name}.jpg');bpy.ops.render.render(write_still=True)
if '--images-only' not in args:
    for o in list(sc.objects):
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
    for name,x in entry_hinges.items():
        hinge=bpy.data.objects.new(name,None)
        sc.collection.objects.link(hinge)
        hinge.location=(*xy(x,331),0)
        bpy.context.view_layer.update()
        for leaf_part in [o for o in sc.objects if o.name.startswith(name+'_')]:
            leaf_part.parent=hinge
            leaf_part.matrix_parent_inverse=hinge.matrix_world.inverted()
    strip_for_glb()
    (assets/f'{model_prefix}-collision.json').write_text(json.dumps([[round(v,4) for v in r] for r in solids],separators=(',',':')))
    bpy.ops.export_scene.gltf(filepath=str(assets/f'{model_prefix}-office.glb'),export_format='GLB',export_yup=True,export_lights=False,export_cameras=False)
