import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'

const browser=await chromium.launch({headless:true})
const page=await browser.newPage({viewport:{width:1440,height:1200}})
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
const state=()=>page.evaluate(async()=> (await fetch('/api/race')).json())
try {
  await page.goto((process.env.DEMO_URL||'http://127.0.0.1:8000')+'/?view=camera')
  await page.getByText('GAZEBO CONNECTED').waitFor({timeout:20000})
  await page.getByRole('button',{name:'Reset',exact:true}).click()
  await page.waitForTimeout(1000)
  await page.getByRole('button',{name:'Start race',exact:true}).click()
  let previous, initial, leaderChange
  const events=[], orders=new Set(), leaders=new Set()
  const deadline=Date.now()+28000
  while(Date.now()<deadline){
    const current=await state()
    if(current.race_time>1 && current.race_time<18 && current.cars.every(c=>c.visible && c.status==='RACING')) {
      orders.add(current.cars.map(c=>c.id).join(','))
      leaders.add(current.cars[0].id)
      if(!initial) {
        initial=current
        await page.screenshot({path:'../verification/overtakes-before.png',fullPage:true})
      }
      if(previous){
        for(const car of current.cars) for(const other of current.cars){
          const before=previous.cars.find(c=>c.id===car.id), ahead=previous.cars.find(c=>c.id===other.id)
          if(before.position>ahead.position && car.position<other.position
            && Math.abs(before.total_progress-ahead.total_progress)<.03
            && car.total_progress>=before.total_progress && other.total_progress>=ahead.total_progress){
            events.push({time:current.race_time,passing:car.id,passed:other.id,
              before:previous.cars.map(c=>c.id),after:current.cars.map(c=>c.id)})
          }
        }
      }
      if(!leaderChange && initial.cars[0].id!==current.cars[0].id){
        leaderChange=current
        await page.screenshot({path:'../verification/overtakes-after.png',fullPage:true})
      }
      previous=current
    }
    if(current.race_time>18) break
    await page.waitForTimeout(100)
  }
  assert.ok(events.length>=2,'At least two nearby, forward tracked passes must change ranking')
  assert.ok(leaders.size>=2,'The camera-tracked race leader must change')
  assert.ok(orders.size>=3,'At least three different leaderboard orders must be observed')
  assert.match(await page.getByLabel('Recent overtakes').innerText(),/K0\d passed K0\d/)
  const rows=await page.getByRole('row',{name:/Select Kart/}).all()
  assert.equal(rows.length,4)
  // The rendered timing tower must preserve server order (allow one websocket tick).
  const rendered=await Promise.all(rows.map(row=>row.getAttribute('aria-label')))
  assert.ok(rendered.every((label,i)=>label.endsWith(`position ${i+1}`)))
  await page.screenshot({path:'../verification/overtakes-feed.png',fullPage:true})
  await page.getByRole('button',{name:'Reset',exact:true}).click()
  await page.waitForTimeout(1000)
  assert.doesNotMatch(await page.getByLabel('Recent overtakes').innerText(),/passed/)
  await page.getByRole('button',{name:'Start race',exact:true}).click()
  assert.deepEqual(errors,[])
  await fs.writeFile('../verification/overtakes-browser-results.json',JSON.stringify({passed:true,
    checks:['actual Gazebo camera detections','multiple continuous passes','leader changes','rendered ranking',
      'recent passes feed','reset clears feed'],initial,leaderChange,orders:[...orders],leaders:[...leaders],events,errors},null,2)+'\n')
  console.log(`PASS: ${events.length} passes, ${leaders.size} leaders, ${orders.size} leaderboard orders`)
} finally {await browser.close()}
