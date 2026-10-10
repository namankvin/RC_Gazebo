import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
const browser=await chromium.launch({headless:true})
const page=await browser.newPage({viewport:{width:1440,height:1100}})
const errors=[]
page.on('pageerror',error=>errors.push(error.message))
try {
 await page.goto(process.env.DEMO_URL||'http://127.0.0.1:8010')
 await page.getByText('SIMULATION CONNECTED').waitFor()
 await page.getByText('Track map, mask & checkpoints',{exact:true}).click()
 const preview=page.locator('.track-assets img')
 for(const name of ['Fixed map','Track mask','Red centerline & checkpoints']) {
   await page.getByRole('button',{name,exact:true}).click()
   await page.waitForFunction(()=>{const img=document.querySelector('.track-assets img');return img.complete&&img.naturalWidth===1280})
   assert.equal(await preview.isVisible(),true)
 }
 assert.ok(await page.getByText(/Sample map from the Gazebo circuit/).isVisible())
 assert.equal(await page.locator('.track-assets a').count(),4)
 await page.screenshot({path:'../verification/track-assets-desktop.png',fullPage:true})
 const leaderboard=await page.evaluate(async()=> (await fetch('/api/leaderboard')).json())
 assert.equal(leaderboard.cars.length,4)
 for(const car of leaderboard.cars) assert.equal(car.total_progress,car.lap_number+car.track_progress)
 await page.setViewportSize({width:390,height:844})
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await page.screenshot({path:'../verification/track-assets-mobile.png',fullPage:true})
 assert.deepEqual(errors,[])
 await fs.writeFile('../verification/track-browser-results.json',JSON.stringify({passed:true,checks:['fixed map','binary mask view','red centerline and checkpoints','download links','compact leaderboard contract','mobile layout'],leaderboard,errors},null,2))
 console.log('PASS: fixed map, mask, centerline, checkpoint views and leaderboard contract')
} finally {await browser.close()}
