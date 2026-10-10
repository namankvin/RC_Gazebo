import {useEffect, useRef, useState} from 'react'

type Point = [number, number]
type Calibration = {camera_points:Point[];track_points:Point[];frame_size?:number[];camera_matrix?:number[][];distortion_coefficients?:number[]}
export type VisionState = {source:string;connected:boolean;error:string|null;synthetic:boolean;calibration_saved:boolean;telemetry:{timestamp:number;cars:{id:number;x:number;y:number;heading:number;visible:boolean}[]};diagnostics:{frame_size?:number[];detected_ids?:number[];unknown_ids?:number[];duplicate_ids?:number[];mapped_cars?:number;processing_ms?:number}}
const origin=(import.meta.env.VITE_API_URL||'').replace(/\/$/,'')
const corners:Point[]=[[0,0],[1,0],[1,1],[0,1]]

async function request(path:string,body?:unknown) {
  const response=await fetch(`${origin}${path}`,body===undefined?undefined:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const data=await response.json()
  if(!response.ok) throw new Error(typeof data.detail==='string'?data.detail:'Check the entered values.')
  return data
}

export default function VisionSetup({source,running,vision}:{source:string;running:boolean;vision?:VisionState}) {
  const [open,setOpen]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('')
  const [image,setImage]=useState(''),[size,setSize]=useState([1280,720]),[points,setPoints]=useState<Point[]>([]),[targets,setTargets]=useState<Point[]>(corners)
  const [referenceSource,setReferenceSource]=useState(''),[extra,setExtra]=useState<Partial<Calibration>>({})
  const [video,setVideo]=useState(''),[device,setDevice]=useState('0'),[probe,setProbe]=useState<Point|null>(null),[mapped,setMapped]=useState<Point|null>(null)
  const imageRef=useRef<HTMLImageElement>(null)
  const blobUrl=useRef('')
  useEffect(()=>{setPoints([]);setImage('');setProbe(null);setMapped(null);setMessage('');setError('');setExtra({});return()=>{if(blobUrl.current) URL.revokeObjectURL(blobUrl.current)}},[source])
  async function action(work:()=>Promise<void>) {
    setBusy(true);setError('');setMessage('')
    try {await work()} catch(e) {setError(e instanceof Error?e.message:'Request failed')} finally {setBusy(false)}
  }
  async function capture() {
    const config=await request('/api/calibration')
    const response=await fetch(`${origin}/api/camera/frame?raw=true`)
    if(!response.ok) throw new Error('No camera frame available. Connect an input first.')
    const blob=await response.blob()
    if(blobUrl.current) URL.revokeObjectURL(blobUrl.current)
    blobUrl.current=URL.createObjectURL(blob)
    setImage(blobUrl.current);setReferenceSource(config.source);setPoints([]);setTargets(corners);setProbe(null);setMapped(null)
    const resized=config.calibration.frame_size && config.calibration.frame_size.join(',')!==config.frame_size.join(',')
    setExtra(resized?{}:{camera_matrix:config.calibration.camera_matrix,distortion_coefficients:config.calibration.distortion_coefficients})
  }
  async function save(value?:Calibration) {
    const calibration=value||{...extra,camera_points:points,track_points:targets,frame_size:size}
    await request('/api/calibration',{...calibration,source:value?source:referenceSource})
    setMessage('Calibration saved for this input. Race timing has been reset. Verify known points before racing.')
  }
  function clickImage(event:React.MouseEvent<HTMLImageElement>) {
    const rect=event.currentTarget.getBoundingClientRect()
    const point:Point=[Math.max(0,Math.min(size[0]-1,(event.clientX-rect.left)/rect.width*size[0])),Math.max(0,Math.min(size[1]-1,(event.clientY-rect.top)/rect.height*size[1]))]
    if(points.length<4) setPoints([...points,point])
    else {setProbe(point);action(async()=>{const result=await request('/api/calibration/map',{points:[point]});setMapped(result.points[0])})}
  }
  function download() {
    const config={...extra,camera_points:points,track_points:targets,frame_size:size}
    const url=URL.createObjectURL(new Blob([JSON.stringify(config,null,2)],{type:'application/json'}))
    const anchor=document.createElement('a');anchor.href=url;anchor.download=`calibration-${source}.json`;anchor.click();URL.revokeObjectURL(url)
  }
  return <section className="vision-setup panel">
    <button className="setup-toggle" aria-expanded={open} onClick={()=>setOpen(!open)}><span>◎ Camera setup & calibration</span><span>{open?'Close':'Open setup'} ↗</span></button>
    {open&&<div className="setup-body">
      <p>Prepare the camera input here. {vision?.synthetic?'This input is synthetic; its calibration is kept separate from the physical camera.':'Use a fixed camera and four surveyed points around the track.'} Pause the race before saving calibration.</p>
      <div className="input-settings"><label>Camera device<input aria-label="Camera device" type="number" min="0" max="100" value={device} onChange={e=>setDevice(e.target.value)}/></label><button disabled={busy||running} onClick={()=>action(async()=>{await request('/api/source/camera',{camera_device:Number(device),video_path:video||null})})}>Connect camera</button><label className="video-path">Local video path<input aria-label="Local video path" placeholder="/path/to/overhead_recording.mp4" value={video} onChange={e=>setVideo(e.target.value)}/></label><button disabled={busy||running||!video.trim()} onClick={()=>action(async()=>{await request('/api/source/video',{video_path:video.trim(),camera_device:Number(device)})})}>Open video</button></div>
      <div className="vision-diagnostics"><span>Input: <b>{source}</b></span><span>Frame: <b>{vision?.diagnostics.frame_size?.join(' × ')||'—'}</b></span><span>Tags: <b>{vision?.diagnostics.detected_ids?.join(', ')||'none'}</b></span><span>Unknown IDs: <b>{vision?.diagnostics.unknown_ids?.join(', ')||'none'}</b></span><span>Duplicate IDs: <b>{vision?.diagnostics.duplicate_ids?.join(', ')||'none'}</b></span><span>Processing: <b>{vision?.diagnostics.processing_ms??'—'} ms</b></span><span>Calibration: <b>{vision?.calibration_saved?'saved':'reference defaults'}</b></span></div>
      <div className="calibration-actions"><button disabled={busy} onClick={()=>action(capture)}>Capture reference</button><button disabled={!points.length||busy} onClick={()=>{setPoints(points.slice(0,-1));setProbe(null);setMapped(null)}}>Undo point</button><button disabled={points.length!==4||busy||running||referenceSource!==source} onClick={()=>action(()=>save())}>Save calibration</button><button disabled={points.length!==4} onClick={download}>Export JSON</button><label className="import-calibration">Import JSON<input aria-label="Import calibration JSON" type="file" accept=".json,application/json" disabled={busy||running} onChange={e=>{const file=e.target.files?.[0];if(file) action(async()=>{const value=JSON.parse(await file.text());await save(value);setMessage('Imported calibration saved for this input.')});e.target.value=''}}/></label></div>
      {error&&<div className="error-banner" role="alert">{error}</div>}{message&&<div className="notice" role="status">{message}</div>}
      {image&&<div className="calibration-grid"><div><p className="calibration-instruction">{points.length<4?`Click reference point ${points.length+1} of 4 in perimeter order.`:'Four points selected. Save, then click another surveyed point to test the mapping.'}</p><div className="reference-image"><img ref={imageRef} src={image} alt="Calibration reference" onLoad={e=>setSize([e.currentTarget.naturalWidth,e.currentTarget.naturalHeight])} onClick={clickImage}/><svg viewBox={`0 0 ${size[0]} ${size[1]}`} aria-hidden="true">{points.length>1&&<polyline points={points.map(p=>p.join(',')).join(' ')+(points.length===4?` ${points[0].join(',')}`:'')} fill="none" stroke="#c4f65a" strokeWidth="3"/>}{points.map(([x,y],i)=><g key={i}><circle cx={x} cy={y} r="10" fill="#c4f65a" stroke="#10180a" strokeWidth="2"/><text x={x+13} y={y-13} fill="#c4f65a" fontSize="22">{i+1}</text></g>)}{probe&&<circle cx={probe[0]} cy={probe[1]} r="8" fill="#ff9475"/>}</svg></div>{mapped&&<p className="probe-result">Mapped point: x={mapped[0].toFixed(4)}, y={mapped[1].toFixed(4)} · normalized coordinates</p>}</div><div><p>Enter each point’s corresponding normalized map position. Use surveyed locations; the default values represent the four footprint corners.</p>{targets.map((point,i)=><div className="target-point" key={i}><strong>{i+1}</strong>{point.map((value,axis)=><label key={axis}>{axis?'Map Y':'Map X'}<input aria-label={`Point ${i+1} map ${axis?'Y':'X'}`} type="number" min="0" max="1" step=".001" value={value} onChange={e=>setTargets(targets.map((p,j)=>j===i?p.map((v,k)=>k===axis?Number(e.target.value):v) as Point:p))}/></label>)}<small>{points[i]?`Pixel ${points[i].map(v=>v.toFixed(1)).join(', ')}`:'Awaiting click'}</small></div>)}</div></div>}
      <div className="telemetry-handoff"><strong>Mapped positions · handoff to race processing</strong><p>These observations are before track validation, checkpointing and leaderboard calculation.</p><pre>{JSON.stringify(vision?.telemetry||{timestamp:0,cars:[]},null,2)}</pre></div>
    </div>}
  </section>
}
