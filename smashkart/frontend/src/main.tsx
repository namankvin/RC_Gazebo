import React, {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
import VisionSetup, {type VisionState} from './VisionSetup'

type Car = {id:number; aruco_id:number; name:string; short_name:string; color:string; x:number; y:number; heading:number; position:number; lap:number; progress:number; last_lap_ms:number|null; best_lap_ms:number|null; current_lap_ms:number; gap_to_leader_ms:number; gap_to_ahead_ms:number; gap_laps:number; gap_to_ahead_laps:number; gap_estimated:boolean; ahead_gap_estimated:boolean; speed_mps:number; visible:boolean; status:string}
type Race = {race_time:number; status:string; source:string; source_connected:boolean; source_error:string|null; speed_multiplier:number; cars:Car[]; track_length_m:number; vision?:VisionState}
type Track = {name:string; centreline:number[][]; dimensions_m:number[]; length_m:number; assets?:Record<string,string>;map_sample?:boolean;finish_line?:{a:number[];b:number[]}}
const origin = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const api = (path:string) => `${origin}${path}`
const lapTime = (ms:number|null|undefined) => {
  if (ms == null) return '—'
  const value = Math.max(0, Math.round(ms))
  return `${String(Math.floor(value / 60000)).padStart(2,'0')}:${String(Math.floor(value/1000)%60).padStart(2,'0')}.${String(value%1000).padStart(3,'0')}`
}
const clock = (seconds:number) => `${String(Math.floor(seconds/3600)).padStart(2,'0')}:${String(Math.floor(seconds/60)%60).padStart(2,'0')}:${String(Math.floor(seconds)%60).padStart(2,'0')}`
const gap = (car:Car, ahead=false) => {
  if(!car.visible) return '—'
  if(car.position===1) return ahead ? '—' : 'LEADER'
  const laps = ahead ? car.gap_to_ahead_laps : car.gap_laps
  if(laps) return `+${laps} LAP${laps>1?'S':''}`
  return `${(ahead?car.ahead_gap_estimated:car.gap_estimated)?'≈':'+'}${((ahead?car.gap_to_ahead_ms:car.gap_to_leader_ms)/1000).toFixed(3)}`
}

function useRace() {
  const [race,setRace] = useState<Race|null>(null)
  const [connected,setConnected] = useState(false)
  const [track,setTrack] = useState<Track|null>(null)
  const [error,setError] = useState('')
  const lastMessage = useRef(0)
  useEffect(()=>{
    let disposed=false, socket:WebSocket|undefined, reconnect:ReturnType<typeof setTimeout>, trackRetry:ReturnType<typeof setTimeout>
    async function loadTrack() {
      try { const response=await fetch(api('/api/track')); if(!response.ok) throw new Error('Track configuration unavailable'); const data=await response.json(); if(!disposed) setTrack(data) }
      catch { if(!disposed) trackRetry=setTimeout(loadTrack,2000) }
    }
    function connect() {
      if(disposed) return
      loadTrack()
      const base=origin || window.location.origin
      socket=new WebSocket(`${base.replace(/^http/,'ws')}/ws/race`)
      socket.onmessage=e=>{
        try { const data=JSON.parse(e.data); if(data.type==='race_state') {setRace(data);setConnected(true);lastMessage.current=Date.now()} } catch {setError('Received invalid telemetry')}
      }
      socket.onclose=()=>{setConnected(false); if(!disposed) reconnect=setTimeout(connect,1500)}
      socket.onerror=()=>socket?.close()
    }
    connect()
    const heartbeat=setInterval(()=>{if(Date.now()-lastMessage.current>2500) {setConnected(false);socket?.close()}},1000)
    return ()=>{disposed=true;clearTimeout(reconnect);clearTimeout(trackRetry);clearInterval(heartbeat);socket?.close()}
  },[])
  const [pending,setPending]=useState(false)
  async function command(path:string, body?:unknown) {
    setPending(true);setError('')
    try {
      const response=await fetch(api(path),{method:'POST',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined})
      const data=await response.json()
      if(!response.ok) throw new Error(data.detail || 'Request failed')
      setRace(data)
    } catch(e) {setError(e instanceof Error?e.message:'Backend unavailable')}
    finally {setPending(false)}
  }
  return {race,track,connected,error,setError,command,pending}
}

function TrackMap({track,cars,selected,onSelect}:{track:Track;cars:Car[];selected:number;onSelect:(id:number)=>void}) {
  const path = track.centreline.map(([x,y],i)=>`${i?'L':'M'}${80+x*840},${70+y*680}`).join(' ')+' Z'
  const [fx,fy]=track.centreline[0]
  return <svg className="track-map" viewBox="0 0 1000 820" role="img" aria-label="Live positions on the Crossover Circuit">
    <defs>
      <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#303a2b"/></pattern>
      <pattern id="finish" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#e4ebdc"/><rect width="5" height="5" fill="#131b11"/><rect x="5" y="5" width="5" height="5" fill="#131b11"/></pattern>
      <filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="7"/></filter>
    </defs>
    <rect width="1000" height="820" fill="url(#grid)"/>
    <path d={path} stroke="#0a0e09" strokeWidth="56" fill="none" strokeLinejoin="round"/>
    <path d={path} stroke="#56624b" strokeWidth="44" fill="none" strokeLinejoin="round"/>
    <path d={path} stroke="#273023" strokeWidth="38" fill="none" strokeLinejoin="round"/>
    <path d={path} stroke="#ff4747" strokeWidth="2" fill="none" opacity=".85"/>
    {track.finish_line&&<line x1={80+track.finish_line.a[0]*840} y1={70+track.finish_line.a[1]*680} x2={80+track.finish_line.b[0]*840} y2={70+track.finish_line.b[1]*680} stroke="#c4f65a" strokeWidth="4"/>}
    <text x="560" y="248" className="map-sector">S1</text><text x="717" y="664" className="map-sector">S2</text><text x="182" y="374" className="map-sector">S3</text>
    <text x="528" y="470" className="map-bridge" transform="rotate(-77 528 470)">CROSSOVER</text>
    <rect x={80+fx*840-7} y={70+fy*680-22} width="14" height="44" fill="url(#finish)"/>
    <text x={80+fx*840-28} y={70+fy*680-39} className="map-small">START / FINISH →</text>
    {cars.filter(car=>car.visible).map(car=><g key={car.id} style={{transform:`translate(${80+car.x*840}px, ${70+car.y*680}px)`,opacity:car.visible?1:.35}} className="kart-marker" role="button" tabIndex={0} aria-label={`Select ${car.name}`} onClick={()=>onSelect(car.id)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' ') {e.preventDefault();onSelect(car.id)}}}>
      <rect x="-22" y="-35" width="95" height="66" fill="transparent" pointerEvents="all"/>
      {selected===car.id&&<><circle r="30" fill={car.color} opacity=".16" filter="url(#glow)"/><circle r="25" fill="none" stroke={car.color} strokeWidth="1.5" opacity=".8"/></>}
      <circle r="17" fill={car.color} stroke="#131a0f" strokeWidth="4"/><text textAnchor="middle" dominantBaseline="central" fontSize="16" fontWeight="800" fill="#121810">{car.id}</text>
      <rect x="23" y={car.id%2?-31:10} width="47" height="21" rx="4" fill="#10180f" opacity=".93"/><text x="29" y={car.id%2?-17:24} fill={car.color} fontSize="12" fontWeight="700">{car.short_name}</text>
    </g>)}
    <path d="M82 739 v-26 M69 726 h26" stroke="#76836b" strokeWidth="1"/><text x="108" y="732" className="map-small">22 FT × 18 FT</text>
  </svg>
}

function CameraView({source}:{source:string}) {
  const [frame,setFrame]=useState(''),[failed,setFailed]=useState(false)
  useEffect(()=>{
    let cancelled=false,activeUrl=''
    const update=async()=>{
      try {
        const response=await fetch(api('/api/camera/frame'))
        if(!response.ok) throw new Error('No frame')
        const blob=await response.blob()
        if(cancelled) return
        if(activeUrl) URL.revokeObjectURL(activeUrl)
        activeUrl=URL.createObjectURL(blob);setFrame(activeUrl);setFailed(false)
      } catch {if(!cancelled) setFailed(true)}
    }
    update();const timer=setInterval(update,250)
    return ()=>{cancelled=true;clearInterval(timer);if(activeUrl) URL.revokeObjectURL(activeUrl)}
  },[source])
  return <div className="camera-view">{frame&&!failed?<img src={frame} alt="Overhead camera with ArUco detections"/>:<div className="camera-empty"><span>◎</span><h3>Waiting for overhead frames</h3><p>Start the selected input to view the camera feed.</p></div>}<div className="camera-caption"><span className="pulse-dot"/>{['simulation','vision_demo'].includes(source)?'SYNTHETIC CAMERA · ARUCO DEMO':'OVERHEAD CAMERA · DETECTION OVERLAY'}<span>12 FT OVERHEAD</span></div></div>
}

function TrackAssetsView({track}:{track:Track|null}) {
  const [view,setView]=useState('centerline.png')
  if(!track?.assets?.[view]) return null
  return <details className="panel track-assets"><summary>Track map, mask & checkpoints</summary>
    <p>{track.map_sample?'Sample map from the Gazebo circuit · approximate road width. Replace with the surveyed physical track map before racing.':'Fixed track map supplied by the operator.'}</p>
    <div className="track-asset-tabs" role="group" aria-label="Track asset views">{[['map.png','Fixed map'],['mask.png','Track mask'],['centerline.png','Red centerline & checkpoints']].map(([file,label])=><button key={file} className={view===file?'active':''} onClick={()=>setView(file)}>{label}</button>)}</div>
    <img src={api(track.assets[view])} alt={view==='mask.png'?'Binary track mask: white road, black out of bounds':view==='map.png'?'Predefined fixed track map':'Red racing centerline with finish line and ordered checkpoints'}/>
    <p>White mask pixels accept car positions; black pixels reject them. Visit CP1 → CP2 → CP3, then cross FINISH forward to complete a lap. Ranking uses completed laps + accepted progress.</p>
    <div className="track-asset-tabs">{Object.entries(track.assets).map(([file,url])=><a key={file} href={api(url)} target="_blank" rel="noreferrer">Open {file}</a>)}</div>
  </details>
}

function App() {
  const {race,track,connected,error,setError,command,pending}=useRace()
  const [selected,setSelected]=useState(1)
  const [view,setView]=useState<'tracker'|'camera'>(()=>new URLSearchParams(window.location.search).get('view')==='camera'?'camera':'tracker')
  const previousRace=useRef<Race|null>(null)
  const [passes,setPasses]=useState<{time:number;message:string}[]>([])
  useEffect(()=>{
    const previous=previousRace.current
    previousRace.current=race
    if(!race || !previous) return
    if(race.source!==previous.source || race.race_time<previous.race_time || race.status==='ready') {
      setPasses([]);return
    }
    const elapsed=race.race_time-previous.race_time
    if(elapsed<=0 || elapsed>.5) return
    const events:{time:number;message:string}[]=[]
    for(const car of race.cars) for(const other of race.cars) {
      if(car.id===other.id) continue
      const before=previous.cars.find(c=>c.id===car.id), ahead=previous.cars.find(c=>c.id===other.id)
      if(!before || !ahead || before.position<=ahead.position || car.position>=other.position) continue
      const tracked=[before,ahead,car,other].every(c=>c.visible && c.status==='RACING')
      const gain=car.lap+car.progress-before.lap-before.progress
      const otherGain=other.lap+other.progress-ahead.lap-ahead.progress
      // Announce nearby, continuously tracked passes, excluding reacquisition
      // and first partial-lap resets. Ranking itself remains backend-owned.
      if(tracked && gain>=0 && gain<.04 && otherGain>=0 && otherGain<.04
          && Math.abs(before.lap+before.progress-ahead.lap-ahead.progress)<.03
          && Math.abs(car.lap+car.progress-other.lap-other.progress)<.03) {
        events.push({time:race.race_time,message:`${car.short_name} passed ${other.short_name}`})
      }
    }
    if(events.length) setPasses(old=>[...events,...old].slice(0,3))
  },[race])
  const cars=race?.cars || [], kart=cars.find(c=>c.id===selected)
  const fastest=cars.filter(c=>c.best_lap_ms!=null).sort((a,b)=>a.best_lap_ms!-b.best_lap_ms!)[0]
  const running=race?.status==='running'
  const sourceConnected=connected&&race?.source_connected
  return <div className="app-shell">
    <header className="topbar"><a href="/" className="brand"><span className="brand-icon">///</span>SMASHKART<span className="brand-live">LIVE</span></a><div className="header-right"><span className={`connection ${sourceConnected?'online':''}`}><span className="pulse-dot"/>{(race?.source||'simulation').toUpperCase()} <b>{sourceConnected?'CONNECTED':'DISCONNECTED'}</b></span><span className="session-tag">LOCAL SESSION <span>01</span></span></div></header>
    <main>
      <div className="page-heading"><div><div className="eyebrow">RACE CONTROL <span>/</span> LIVE TIMING</div><h1>Every kart. <em>Every second.</em></h1><p>Your circuit, live. Position tracking and precision timing in one view.</p></div><div className="session-state"><span className={running?'status-light active':'status-light'}/><div><small>SESSION STATUS</small><strong>{race?.status==='ready'?'Ready to race':running?'Race in progress':race?.status==='paused'?'Session paused':'Connecting…'}</strong></div></div></div>
      {error&&<div role="alert" className="error-banner">{error}<button aria-label="Dismiss error" onClick={()=>setError('')}>×</button></div>}
      {!connected&&<div className="notice">Connecting to race control… Keep the backend running. Telemetry reconnects automatically.</div>}
      {race?.source_error&&<div className="notice">{race.source_error}</div>}
      <section className="metrics" aria-label="Race overview"><div><span>SESSION TIME</span><strong className="mono" data-testid="race-clock">{clock(race?.race_time||0)}</strong><small>{running?'Clock running':race?.status==='paused'?'Clock paused':'Awaiting green flag'}</small></div><div><span>LEADING KART</span><strong>{cars[0]?.visible?<><i style={{background:cars[0].color}}/>{cars[0].short_name}</>:'—'}</strong><small>{cars[0]?.visible?cars[0].name:'Grid standing by'}</small></div><div><span>COMPLETED LAPS</span><strong className="mono">{Math.max(0,...cars.map(c=>c.lap))}<sub> LAPS</sub></strong><small>40 timing checkpoints</small></div><div className="fastest"><span>FASTEST LAP <b>↗</b></span><strong className="mono">{lapTime(fastest?.best_lap_ms)}</strong><small>{fastest?`${fastest.short_name} · session best`:'First lap sets the benchmark'}</small></div></section>
      <div className="dashboard-grid">
        <section className="track-panel panel"><div className="panel-heading"><div><span className="eyebrow">CIRCUIT 01</span><h2>{track?.name||'Crossover Circuit'}</h2></div><div className="view-tabs" role="tablist" aria-label="Circuit view"><button role="tab" aria-selected={view==='tracker'} className={view==='tracker'?'active':''} onClick={()=>setView('tracker')}>Track map</button><button role="tab" aria-selected={view==='camera'} className={view==='camera'?'active':''} onClick={()=>setView('camera')}>Camera</button></div></div>
          <div className="map-wrapper">{view==='tracker'?(track?<TrackMap track={track} cars={cars} selected={selected} onSelect={setSelected}/>:<div className="map-loading">Loading circuit…</div>):<CameraView source={race?.source||'simulation'}/>}</div>
          <div className="map-footer"><div className="legend">{[...cars].sort((a,b)=>a.id-b.id).map(car=><button key={car.id} onClick={()=>setSelected(car.id)} className={selected===car.id?'selected':''}><i style={{background:car.color}}/>{car.short_name}</button>)}</div><span>{track?`${track.length_m.toFixed(1)} M LAP`:'—'} <b>·</b> CLOCKWISE</span></div>
        </section>
        <section className="timing-panel panel"><div className="panel-heading"><div><span className="eyebrow">LIVE CLASSIFICATION</span><h2>Timing tower</h2></div><span className="live-badge"><span className="pulse-dot"/>{connected?'LIVE':'OFFLINE'}</span></div>
          <div className="table-scroll"><table><thead><tr><th>POS</th><th>KART</th><th>LAPS</th><th>GAP</th><th>LAST / BEST</th></tr></thead><tbody>{cars.map(car=><tr key={car.id} tabIndex={0} className={`${selected===car.id?'selected':''} ${!car.visible?'not-visible':''}`} aria-label={`Select ${car.name} in position ${car.position}`} onClick={()=>setSelected(car.id)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' ') {e.preventDefault();setSelected(car.id)}}}><td><span className={`position ${car.position===1?'leader':''}`}>{String(car.position).padStart(2,'0')}</span></td><td><div className="kart-name"><i style={{background:car.color}}/><div><strong>{car.short_name}</strong><small>{car.visible?car.name:'Not visible'}</small></div></div></td><td className="mono laps-cell">{car.lap}</td><td className={`gap-cell mono ${car.position===1?'leader-gap':''}`}>{gap(car)}</td><td className="lap-cell mono"><span>{lapTime(car.last_lap_ms)}</span><small className={fastest?.id===car.id?'purple':''}>{fastest?.id===car.id?'◆ ':''}{lapTime(car.best_lap_ms)}</small></td></tr>)}</tbody></table></div>
          <div className="tower-note"><span>◆ Session fastest</span><span>≈ Estimated gap</span></div>
          <div className="overtake-feed" aria-label="Recent overtakes" aria-live="polite"><strong>Recent overtakes</strong>{passes.length?passes.map(pass=><div key={`${pass.time}-${pass.message}`}><span>{pass.message}</span><time>{clock(pass.time)}</time></div>):<p>Watching for continuously tracked passes…</p>}</div>
          <div className="selected-kart" style={{'--kart-color':kart?.color||'#c4f65a'} as React.CSSProperties}><div className="selected-heading"><div><span className="eyebrow">KART TELEMETRY</span><h3>{kart?.name||'Select a kart'} <span>{kart?`P${kart.position}`:'—'}</span></h3></div><span className="kart-number">{String(selected).padStart(2,'0')}</span></div><div className="detail-grid"><div><small>CURRENT LAP</small><strong className="mono">{lapTime(kart?.current_lap_ms)}</strong></div><div><small>INTERVAL AHEAD</small><strong className="mono">{kart?gap(kart,true):'—'}</strong></div><div><small>SPEED</small><strong className="mono">{kart?.speed_mps.toFixed(2)||'0.00'} <sub>M/S</sub></strong></div><div><small>TAG / STATUS</small><strong className="tag-status">#{kart?.aruco_id||selected} <span>{kart?.visible?(kart.status!=='RACING'?kart.status:running?'RACING':race?.status==='paused'?'PAUSED':'READY'):'NOT VISIBLE'}</span></strong></div></div><div className="progress-label"><span>LAP PROGRESS</span><b>{Math.round((kart?.progress||0)*100)}%</b></div><div className="progress-bar"><span style={{width:`${(kart?.progress||0)*100}%`}}/></div></div>
        </section>
      </div>
      <section className="controls panel"><div className="control-label"><span className="control-icon">⚑</span><div><strong>Session controls</strong><small>{race?.source==='simulation'?'Deterministic four-kart simulation':'Overhead vision telemetry'}</small></div></div><div className="source-picker"><label htmlFor="source">INPUT SOURCE</label><select id="source" value={race?.source||'simulation'} disabled={pending||!connected} onChange={e=>command(`/api/source/${e.target.value}`)}><option value="simulation">Simulation</option><option value="vision_demo">Synthetic camera (ArUco)</option><option value="gazebo">Gazebo camera</option><option value="video">Video file</option><option value="camera">Physical camera</option></select></div><div className="speed-picker" aria-label="Simulation speed">{[1,2,5].map(speed=><button key={speed} disabled={pending||!connected||race?.source!=='simulation'} className={race?.speed_multiplier===speed?'active':''} onClick={()=>command('/api/race/speed',{multiplier:speed})}>{speed}×</button>)}</div><div className="control-buttons"><button className="reset-button" aria-label="Reset" disabled={pending||!connected} onClick={()=>command('/api/race/reset')}>↺ <span>Reset</span></button><button className={running?'pause-button':'start-button'} aria-label={running?'Pause':race?.status==='paused'?'Resume race':'Start race'} disabled={pending||!connected} onClick={()=>command(running?'/api/race/pause':'/api/race/start')}>{running?'Ⅱ':'▶'} <span>{running?'Pause':race?.status==='paused'?'Resume race':'Start race'}</span></button></div></section>
      <TrackAssetsView track={track}/>
      <VisionSetup source={race?.source||'simulation'} running={running} vision={race?.vision}/>
      <footer className="page-footer"><span>SMASHKART <b>/</b> PRECISION IN EVERY LAP</span><span>{race?.source==='simulation'?'SIMULATED TELEMETRY':race?.source==='vision_demo'?'SYNTHETIC VISION TELEMETRY':'CAMERA TELEMETRY'} <b>·</b> 20 HZ LIVE UPDATES</span></footer>
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<App/> )
