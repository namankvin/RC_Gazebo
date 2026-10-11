// Optional: run the native race world and a backend on its transport partition first.
import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import path from 'node:path'
import fs from 'node:fs/promises'
const browser=await chromium.launch({headless:true})
const page=await browser.newPage({viewport:{width:1440,height:1100}})
const errors=[]
page.on('pageerror',error=>errors.push(error.message))
try {
 await page.goto(process.env.DEMO_URL||'http://127.0.0.1:8011')
 await page.locator('#source').selectOption('simulation')
 await page.locator('#source').selectOption('gazebo')
 await page.getByText('GAZEBO CONNECTED').waitFor({timeout:20000})
 await page.getByRole('button',{name:/Camera setup & calibration/}).click()
 await page.getByLabel('Import calibration JSON').setInputFiles(path.resolve('../data/generated/gazebo-race/calibration.json'))
 await page.getByRole('status').filter({hasText:'Imported calibration saved'}).waitFor()
 await page.getByRole('button',{name:'Start race',exact:true}).click()
 const deadline=Date.now()+20000
 let sample
 while(Date.now()<deadline){
   sample=await page.evaluate(async()=> (await fetch('/api/telemetry')).json())
   if(sample.telemetry.cars.length===4 && sample.telemetry.timestamp>2) break
   await page.waitForTimeout(100)
 }
 assert.ok(sample.telemetry.timestamp>2,'Native race clock must advance beyond two seconds')
 assert.equal(sample.telemetry.cars.length,4)
 const first=sample.telemetry.cars
 await page.waitForTimeout(1000)
 sample=await page.evaluate(async()=> (await fetch('/api/telemetry')).json())
 const moving=sample.telemetry.cars.filter(car=>{
   const previous=first.find(item=>item.id===car.id)
   return previous && Math.hypot(car.x-previous.x,car.y-previous.y)>.005
 }).map(car=>car.id)
 assert.equal(moving.length,4,'All four detected tags must move in the browser telemetry')
 await page.getByRole('tab',{name:'Camera',exact:true}).click()
 await page.getByRole('img',{name:'Overhead camera with ArUco detections'}).waitFor()
 await page.screenshot({path:'../verification/native-race-browser.png',fullPage:true})
 await page.getByRole('button',{name:'Pause',exact:true}).click()
 assert.deepEqual(errors,[])
 await fs.writeFile('../verification/native-browser-results.json',JSON.stringify({passed:true,checks:['native Gazebo stream','virtual-plane calibration import','four actual tag detections','all four tags move','race clock advances','camera in browser'],moving,sample,errors},null,2))
 console.log('PASS: native moving Gazebo ArUco camera in browser')
} finally {await browser.close()}
