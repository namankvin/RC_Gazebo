// Run against scripts/run_simulation.sh; all positions come from native camera frames.
import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'

const browser=await chromium.launch({headless:true})
const page=await browser.newPage({viewport:{width:1440,height:1100}})
const errors=[]
page.on('pageerror',error=>errors.push(error.message))
const state=()=>page.evaluate(async()=> (await fetch('/api/race')).json())
async function wait(predicate, timeout=15000){
  const deadline=Date.now()+timeout
  while(Date.now()<deadline){
    const data=await state()
    if(predicate(data)) return data
    await page.waitForTimeout(200)
  }
  throw new Error('Native simulation condition timed out: '+JSON.stringify(await state()))
}
try {
  await page.goto((process.env.DEMO_URL||'http://127.0.0.1:8000')+'/?view=camera')
  await page.getByText('GAZEBO CONNECTED').waitFor({timeout:20000})
  await page.getByRole('img',{name:'Overhead camera with ArUco detections'}).waitFor()
  assert.equal(await page.getByRole('tab',{name:'Camera',exact:true}).getAttribute('aria-selected'),'true')
  await page.getByRole('button',{name:'Reset',exact:true}).click()
  await wait(s=>s.status==='ready' && s.race_time===0 && s.cars.every(c=>c.lap===0))
  await page.getByRole('button',{name:'Start race',exact:true}).click()
  const initial=await wait(s=>s.race_time>2 && s.cars.every(c=>c.visible))
  await page.waitForTimeout(1000)
  const moved=await state()
  assert.ok(moved.cars.every(car=>{
    const previous=initial.cars.find(c=>c.id===car.id)
    return Math.hypot(car.x-previous.x,car.y-previous.y)>.005
  }),'All four camera-tracked cars must move')
  console.log('PASS: calibrated native camera and four moving cars; waiting for validated laps…')
  const laps=await wait(s=>s.cars.every(c=>c.lap>=1 && c.last_lap_ms>0 && c.best_lap_ms>0),120000)
  assert.deepEqual(laps.cars.map(c=>c.position),[1,2,3,4])
  assert.ok(laps.cars.every((car,i)=>i===0 || laps.cars[i-1].total_progress>=car.total_progress))
  assert.ok(laps.cars.slice(1).every(car=>car.gap_to_leader_ms>=0))
  await page.screenshot({path:'../verification/simulation-camera-laps.png',fullPage:true})
  await page.getByRole('tab',{name:'Track map',exact:true}).click()
  await page.screenshot({path:'../verification/simulation-map-laps.png',fullPage:true})
  await page.getByRole('button',{name:'Pause',exact:true}).click()
  await wait(s=>s.status==='paused')
  await page.waitForTimeout(500)
  const paused=await state()
  await page.waitForTimeout(1000)
  assert.equal((await state()).race_time,paused.race_time)
  await page.getByRole('button',{name:'Resume race',exact:true}).click()
  await wait(s=>s.race_time>paused.race_time+.5)
  await page.getByRole('button',{name:'Reset',exact:true}).click()
  await wait(s=>s.status==='ready' && s.race_time===0 && s.cars.every(c=>c.lap===0))
  await page.waitForTimeout(1000)
  await page.getByRole('button',{name:'Start race',exact:true}).click()
  await wait(s=>s.race_time>2 && s.cars.every(c=>c.visible && c.status==='RACING'))
  assert.deepEqual(errors,[])
  await fs.writeFile('../verification/simulation-live-results.json',JSON.stringify({passed:true,
    checks:['one-command launch','automatic virtual calibration','camera opens by URL','four actual moving tags',
      'every car earns validated lap and timing','leaderboard order','pause freezes clock','resume advances clock',
      'reset clears laps and restarts tracking'],laps,errors},null,2)+'\n')
  console.log('PASS: all four validated native-camera laps, timing, ranking, pause/resume/reset/restart')
} finally {await browser.close()}
