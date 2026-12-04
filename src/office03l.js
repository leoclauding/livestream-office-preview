import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {entranceDoors,storageDoor} from "./entrance-doors.js";
import {WalkControls,isFree} from "./walk-controls.js";
import {loadSurfaceSet,setSurface,makeCorridorReflection} from "./walk-surfaces.js";

const $=id=>document.getElementById(id);
const assetRoot=new URL(".",import.meta.url);
const mobile=matchMedia("(pointer:coarse)").matches;
const world=(x,y)=>[(x-644)/30,(y-197)/30];
const locations={
  arrival:["电梯厅",763,570,763,333],
  corridor:["公司招牌与入口",763,370,713,335],
  entrance:["玻璃主入口",706,379,656,331],
  reception:["接待大堂",667,297,657,138],
  frontdesk:["接待工作台",680,151,644,202],
  lounge:["沙发等候区",837,274,973,211],
  exhibit:["产品展示墙",823,263,954,323],
  tea:["茶室与吧台",1099,131,1180,158],
  meeting:["会议室",1098,230,1184,274],
  studio:["直播室",974,117,1058,94],
  work:["公共办公区",557,286,357,126],
  owner:["老板办公室一",160,181,90,148],
  director:["老板办公室二",158,294,88,341],
  interview:["人事面试室",748,119,797,86],
  pantry:["茶水间",894,124,851,95],
  storage:["杂物室",619,113,703,94]
};
const scheme=new URLSearchParams(location.search).get("layout");
const straight=scheme==="straight", original=scheme==="03n1";
const prefix=straight?"03n-straight":original?"03n1":"03l";
const roomSizes={owner:"4.5 × 6.6",director:"4.5 × 4.3",storage:"4.1 × 2.3",interview:"4.1 × 2.3",studio:"4.5 × 2.3",tea:"5.3 × 4.8",meeting:"5.3 × 4.1"};
if(straight){
 delete locations.pantry;
 Object.assign(locations,{
  corridor:["电梯厅正门",763,385,763,138],
  entrance:["玻璃主入口",763,384,763,180],
  reception:["接待大堂",763,287,763,150],
  frontdesk:["接待工作台",786,151,752,202],
  row4:["第四排工作台",660,293,583,138],
  interview:["03 人事面试室",848,118,884,88],
  storage:["02 杂物室",736,113,809,90],
  staff:["杂物室隐形门",669,119,702,111]
 });
}
if(original)delete locations.entrance;
if(straight||original){
 const label=straight?"03N.1B 修订 02":"03N.1 原案";
 document.title=label+" · 办公室三维漫游";
 $("status").textContent="正在打开"+label;
 $("view").setAttribute("aria-label",label+"三维漫游");
 $("pano-link").textContent=straight?"看原案":"看直入方案";
 $("pano-link").href="./walk.html?layout="+(straight?"03n1":"straight")+"#room=arrival";
}
function groundFurniture(bounds){
 const feet=bounds.filter(([x,z,X,Z])=>X-x>.3&&Z-z>.3&&X-x<4.2&&Z-z<3);
 const stamp=document.createElement("canvas");stamp.width=stamp.height=64;
 const ctx=stamp.getContext("2d"),pixels=ctx.createImageData(64,64);
 for(let j=0;j<64;j++)for(let i=0;i<64;i++){
  const edge=Math.max(0,1-Math.max(Math.abs(i-31.5),Math.abs(j-31.5))/31.5);
  const t=Math.min(1,edge*3.5);pixels.data[(j*64+i)*4+3]=Math.round(255*t*t*(3-2*t));
 }
 ctx.putImageData(pixels,0,0);
 const mat=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(stamp),transparent:true,opacity:.18,depthWrite:false});
 const mesh=new THREE.InstancedMesh(new THREE.PlaneGeometry(1,1),mat,feet.length),pose=new THREE.Object3D();
 pose.rotation.x=-Math.PI/2;
 feet.forEach(([x,z,X,Z],i)=>{
  pose.position.set((x+X)/2,.028,(z+Z)/2);pose.scale.set(X-x+.24,Z-z+.24,1);
  pose.updateMatrix();mesh.setMatrixAt(i,pose.matrix);
 });mesh.renderOrder=3;return mesh;
}
// Project the actual glyph faces into a soft light mask against the timber.
function signHalo(face){
 const bounds=new THREE.Box3().setFromObject(face),size=bounds.getSize(new THREE.Vector3());
 const pad=.15,width=size.x+2*pad,height=size.y+2*pad;
 const mask=document.createElement("canvas");
 const density=320;mask.width=Math.ceil(width*density);mask.height=Math.ceil(height*density);
 const ctx=mask.getContext("2d"),geometry=face.geometry,index=geometry.index;
 const position=geometry.attributes.position,points=[];
 for(let i=0;i<position.count;i++){
  const v=new THREE.Vector3().fromBufferAttribute(position,i).applyMatrix4(face.matrixWorld);
  points.push([(v.x-bounds.min.x+pad)*density,(bounds.max.y-v.y+pad)*density]);
 }
 ctx.fillStyle="#ffe0ad";ctx.beginPath();
 for(let i=0;i<(index?.count??position.count);i+=3){
  const a=points[index?index.getX(i):i],b=points[index?index.getX(i+1):i+1],c=points[index?index.getX(i+2):i+2];
  if((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>=0)continue;
  ctx.moveTo(...a);ctx.lineTo(...b);ctx.lineTo(...c);ctx.closePath();
 }
 ctx.fill();
 const glow=document.createElement("canvas");glow.width=mask.width;glow.height=mask.height;
 const g=glow.getContext("2d");
 for(const [blur,intensity] of [[12,.9],[5,.8]]){
  g.filter="blur("+blur+"px)";g.globalAlpha=intensity;g.drawImage(mask,0,0);
 }
 const tex=new THREE.CanvasTexture(glow);tex.colorSpace=THREE.SRGBColorSpace;
 const mat=new THREE.MeshBasicMaterial({map:tex,color:0xffdfad,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false});
 const halo=new THREE.Mesh(new THREE.PlaneGeometry(width,height),mat);
 // Both faces are mounted on the same 1.75-plan-unit standoff.
 bounds.getCenter(halo.position);halo.position.z+=.003-1.75/30;
 return halo;
}
async function data(path){
 const response=await fetch(new URL(path,assetRoot));if(!response.ok)throw new Error(path);
 return response.json();
}
async function init(){
 const canvas=$("view"),scene=new THREE.Scene();
 const renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:"high-performance"});
 renderer.setPixelRatio(Math.min(devicePixelRatio,mobile?1.35:1.7));
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.91;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
 renderer.shadowMap.autoUpdate=false;
 const [model,bounds,{sky,byKey}]=await Promise.all([
  new GLTFLoader().loadAsync(new URL(prefix+"-office.glb?v=03nb-r2",assetRoot).href),
  data(prefix+"-collision.json?v=03nb-r2"),data("../design/material-library.json").then(lib=>loadSurfaceSet(lib,assetRoot,renderer,mobile))
 ]);
 sky.mapping=THREE.EquirectangularReflectionMapping;scene.environment=sky;
 scene.environmentIntensity=.72;scene.environmentRotation.y=2.0;
 scene.background=sky;scene.backgroundRotation.y=2.0;scene.backgroundBlurriness=.012;
 scene.backgroundIntensity=.9;
 scene.add(new THREE.HemisphereLight(0xfff5e5,0x97908b,.81));
 const sun=new THREE.DirectionalLight(0xffebd0,1.28);sun.position.set(-13,17,-15);
 sun.castShadow=true;Object.assign(sun.shadow.camera,{left:-24,right:24,top:15,bottom:-15,far:80});
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.mapSize.set(mobile?1024:2048,mobile?1024:2048);
 sun.shadow.bias=-.00025;sun.shadow.normalBias=.018;scene.add(sun);
 for(const [px,py,power,color] of [[763,470,24,0xffe0b8],[763,603,24,0xffe3bb],[763,364,19,0xffe6bf],[straight?763:657,362,18,0xffdeb6],[917,228,26,0xffdfa9],[909,302,28,0xffce91],[straight?763:658,196,21,0xffe7c4],[1136,112,16,0xffdbab],[1210,152,10,0xffdab3],[1168,266,20,0xffe6c8],[1016,96,12,0xffffff],[398,175,30,0xffedd4]]){
  const [x,z]=world(px,py),lamp=new THREE.PointLight(color,power,11,2);
  lamp.position.set(x,2.8,z);scene.add(lamp);
 }
 const group=model.scene,roof=[],blinds=new Map(),materials=new Set();
 group.traverse(mesh=>{
  if(!mesh.isMesh)return;
  const mat=mesh.material;
  if(!materials.has(mat)){
   if(byKey.has(mat.name))setSurface(mat,byKey.get(mat.name));
   if(mat.name==="glass"){
    mat.transparent=true;mat.opacity=.105;mat.depthWrite=false;mat.transmission=0;
    mat.roughness=.12;mat.color.set("#c6d7dc");mat.side=THREE.DoubleSide;
   }
   materials.add(mat);
  }
  const ceiling=mesh.name.startsWith("Roof"),glass=mat.name==="glass";
  if(ceiling)roof.push(mesh);
  const drop=/^Blind(\d+)/.exec(mesh.name);
  if(drop){
   const depth=Number(drop[1])/100;
   if(!blinds.has(depth))blinds.set(depth,[]);
   blinds.get(depth).push(mesh);
  }
  mesh.castShadow=!ceiling&&!glass;mesh.receiveShadow=!glass;
 });
 scene.add(group,groundFurniture(bounds));
 group.updateMatrixWorld(true);
 for(const label of ['Reception','Corridor']){
  const face=group.getObjectByName(label+'Name_dfc7a2');
  if(face)scene.add(signHalo(face));
 }
 const rollers=[];
 for(const [depth,panels] of blinds){
  const pivot=new THREE.Group();pivot.position.y=2.97;scene.add(pivot);
  const hemGroup=new THREE.Group();scene.add(hemGroup);
  for(const panel of panels){
   if(panel.material.name==="bronze")hemGroup.attach(panel);
   else pivot.attach(panel);
  }
  rollers.push({pivot,hemGroup,depth});
 }
 const shade=$("shade"),shadeModes=["放下卷帘","收起卷帘","还原卷帘"];let shadeMode=0;
 shade.hidden=false;shade.textContent=shadeModes[0];
 shade.onclick=()=>{
  shadeMode=(shadeMode+1)%3;
  for(const {pivot,hemGroup,depth} of rollers){
   const drop=shadeMode===0?depth:shadeMode===1?2.82:.08;
   pivot.scale.y=drop/depth;
   hemGroup.position.y=depth-drop;
  }
  shade.textContent=shadeModes[shadeMode];renderer.shadowMap.needsUpdate=true;dirty=true;
 };
 const reflect=renderer.extensions.has("EXT_color_buffer_float")?makeCorridorReflection(mobile):null;
 if(reflect){
  reflect.scale.set(10.98/2.26,6.12/14.4,1);
  const [x,z]=world(908,228);reflect.position.set(x,.004,z);scene.add(reflect);
 }
 const eye=new THREE.PerspectiveCamera(63,1,.045,180),bird=new THREE.OrthographicCamera(-1,1,1,-1,.1,150);
 const orbit=new OrbitControls(bird,canvas);orbit.enablePan=false;orbit.minZoom=.7;orbit.maxZoom=3.8;orbit.maxPolarAngle=Math.PI*.32;
 const walker=new WalkControls(eye,canvas,{joystick:$("joystick")});
 const colliders=bounds.map(([minX,minZ,maxX,maxZ])=>({minX,minZ,maxX,maxZ}));
 const updateDoors=original?null:entranceDoors(group,colliders);
 let updateStorage=null;
 if(straight){
  const panel=group.getObjectByName("StockPocket_wood");
  const {min,max}=new THREE.Box3().setFromObject(panel);
  updateStorage=storageDoor(panel,{minX:min.x,maxX:max.x,minZ:min.z,maxZ:max.z},colliders);
 }
 walker.setModel({colliders,heights:{eye:1.56}});
 const menu=$("destination");
 for(const [id,[label]] of Object.entries(locations))menu.add(new Option(label,id));
 const neutral=new THREE.Color("#d5d1c7");
 let inside=true,dirty=true,lastLocation="arrival";
 function resetInput(){walker.keys.clear();walker.look=null;walker.stick=null;walker.showStick();}
 function move(id){
  const where=locations[id]||locations.reception;
  const [,px,py,tx,ty]=where;
  const [x,z]=world(px,py);
  if(!isFree(x,z,.215,colliders))console.warn("空间起点需要微调",id);
  walker.teleport([x,z],Math.atan2(px-tx,py-ty));walker.pitch=-.08;walker.apply();
  lastLocation=id;menu.value=id;if(!straight&&!original)$("pano-link").href="./walk.html?panorama="+(id==="tea"?"tea":"lounge");setMode(true);
 }
 function setMode(value){
  inside=value;walker.enabled=value;orbit.enabled=!value;resetInput();dirty=true;
  roof.forEach(o=>o.visible=value);
  scene.background=value?sky:neutral;
  if(reflect)reflect.visible=value;
  renderer.shadowMap.needsUpdate=true;
  if(!value){bird.position.set(0,43,19);orbit.target.set(0,0,6.3);bird.zoom=1;bird.updateProjectionMatrix();orbit.update();}
  $("mode").textContent=value?"全层鸟瞰":"返回室内";$("mode").setAttribute("aria-pressed",String(!value));
  $("location").textContent=value?locations[lastLocation][0]:"全层鸟瞰";
  if(value&&straight&&roomSizes[lastLocation]){
   $("location").textContent+=" · 宽 × 深约 "+roomSizes[lastLocation]+" 米";
  }
  $("help").textContent=value?(mobile?"左侧滑动行走　·　右侧滑动转向":"WASD 行走　·　拖动转向"):"拖动旋转　·　缩放查看";
 }
 menu.onchange=()=>move(menu.value);
 $("mode").onclick=()=>setMode(!inside);
 function resize(){
  const w=canvas.clientWidth,h=canvas.clientHeight,a=w/h;
  renderer.setSize(w,h,false);eye.aspect=a;eye.updateProjectionMatrix();
  const half=Math.max(12.3,21.5/a);bird.left=-half*a;bird.right=half*a;bird.top=half;bird.bottom=-half;bird.updateProjectionMatrix();dirty=true;
 }
 resize();window.addEventListener("resize",resize);orbit.addEventListener("change",()=>dirty=true);
 const id=new URLSearchParams(location.hash.slice(1)).get("room");
 const previousStation=straight&&(id==="westlounge"||id==="pantry")?"row4":null;
 move(Object.hasOwn(locations,id)?id:previousStation||({'studio-a':'studio','studio-b':'studio'}[id]||'arrival'));
 if(id==='overview')setMode(false);
 $("mode").disabled=false;menu.disabled=false;
 let prev=performance.now(),snapshot="";
 renderer.setAnimationLoop(now=>{
  const dt=Math.min(.045,(now-prev)/1000);prev=now;
  if(document.hidden)return;
  if(inside){
   const entryMoved=updateDoors?.(walker,dt),storageMoved=updateStorage?.(walker,dt);
   if(entryMoved||storageMoved){dirty=true;renderer.shadowMap.needsUpdate=true;}
   walker.update(dt);
   const key=[walker.x,walker.z,walker.yaw,walker.pitch].join("/");
   if(key!==snapshot)dirty=true;snapshot=key;
  }
  if(!dirty)return;
  renderer.render(scene,inside?eye:bird);dirty=false;
  document.body.dataset.state="ready";
 });
}
async function panorama(id){
 const view=$("view"),menu=$("destination"),renderer=new THREE.WebGLRenderer({canvas:view,antialias:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));renderer.outputColorSpace=THREE.SRGBColorSpace;
 const scene=new THREE.Scene(),eye=new THREE.PerspectiveCamera(72,1,.001,30);
 eye.position.set(.012,0,0);
 const orbit=new OrbitControls(eye,view);orbit.enablePan=false;orbit.enableZoom=false;orbit.rotateSpeed=-.42;
 orbit.minPolarAngle=.14;orbit.maxPolarAngle=Math.PI-.14;
 const sphere=new THREE.SphereGeometry(9,80,48);sphere.scale(-1,1,1);
 const material=new THREE.MeshBasicMaterial({toneMapped:false});
 scene.add(new THREE.Mesh(sphere,material));
 const names={lounge:"大堂全景",tea:"茶室全景"};
 for(const [key,label] of Object.entries(names))menu.add(new Option(label,key));
 function render(){renderer.render(scene,eye);}
 function resize(){renderer.setSize(view.clientWidth,view.clientHeight,false);eye.aspect=view.clientWidth/view.clientHeight;eye.updateProjectionMatrix();render();}
 let sequence=0;
 async function load(key){
  const ticket=++sequence;const map=await new THREE.TextureLoader().loadAsync(new URL("03l-pano-"+key+".jpg?v=03n2",assetRoot).href);
  if(ticket!==sequence){map.dispose();return;}
  map.colorSpace=THREE.SRGBColorSpace;material.map?.dispose();material.map=map;material.needsUpdate=true;
  eye.position.set(.012,0,0);orbit.update();menu.value=key;
  $("location").textContent=names[key];$("mode").textContent="自由行走";
  $("mode").onclick=()=>location.assign("./walk.html#room="+(key==="lounge"?"reception":key));
  $("help").textContent="拖动环看　·　360° 光线追踪全景";
  $("pano-link").hidden=true;document.body.dataset.state="ready";menu.disabled=false;$("mode").disabled=false;resize();
 }
 menu.onchange=()=>load(menu.value).catch(fail);
 orbit.addEventListener("change",render);window.addEventListener("resize",resize);
 view.addEventListener("wheel",e=>{eye.fov=THREE.MathUtils.clamp(eye.fov+e.deltaY*.05,38,88);eye.updateProjectionMatrix();render();},{passive:true});
 await load(id in names?id:"lounge");
}
function fail(e){console.error(e);document.body.dataset.state="error";$("status").textContent="当前设备未能打开三维视图";}
const panoramic=new URLSearchParams(location.search).get("panorama");
(panoramic&&!straight&&!original?panorama(panoramic):init()).catch(fail);
