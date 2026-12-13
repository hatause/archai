'use client'
import {Canvas,useFrame} from '@react-three/fiber'
import {OrthographicCamera} from '@react-three/drei'
import {Vector3} from 'three'
import {useMemo,useRef} from 'react'
import {matrix,project,type Basis} from './house'
function Rig({drawing}:{drawing:HTMLElement}){
 const faces=useMemo(()=>Array.from(drawing.querySelectorAll<SVGElement>('[data-plane],[data-pin]'),el=>({el,pin:!!el.dataset.pin,p:(el.dataset.pin||el.dataset.plane||'').split(' ').map(Number)})),[drawing])
 const position=useRef([.668,.426])
 useFrame(({camera,clock,pointer},delta)=>{
 const v=position.current,s=clock.elapsedTime,d=1-Math.exp(-3*Math.min(delta,.05))
 v[0]+=(.668+pointer.x*.117+Math.sin(s*.32)*.036-v[0])*d
 v[1]+=(.426+pointer.y*.056-v[1])*d
 const [a,e]=v
 camera.position.set(Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)).multiplyScalar(1800)
 camera.lookAt(0,0,0);camera.updateMatrixWorld()
 const b=[new Vector3(1,0,0),new Vector3(0,0,1),new Vector3(0,1,0)].map(p=>{p.transformDirection(camera.matrixWorldInverse);return [p.x,-p.y]}) as Basis
 for(const {el,pin,p} of faces)el.setAttribute('transform',pin?'translate('+project(b,p[0],p[1],p[2]).join(' ')+') rotate('+p[3]+')':matrix(b,p[0],p[1]))
 })
 return <OrthographicCamera makeDefault far={3000}/>
}
export default function Camera({drawing}:{drawing:HTMLElement}){return <div className="camera"><Canvas eventSource={drawing} dpr={1} gl={{antialias:false,alpha:true}}><Rig drawing={drawing}/></Canvas></div>}
