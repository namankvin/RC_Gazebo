import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import path from 'node:path'

const clip=path.resolve(process.env.VISION_DEMO_VIDEO||'../data/generated/vision-demo.avi')
const calibration=clip.replace(/\.[^.]+$/,'.calibration.json')
await fs.access(clip)
const browser=await chromium.launch({headless:true})
const page=await browser.newPage()
const url=process.env.DEMO_URL||'http://127.0.0.1:8010'
const errors=[]
page.on('pageerror',error=>errors.push(error.message))
try {
 await page.goto(url)
 await page.evaluate(()=>fetch('/api/source/simulation',{method:'POST'}))
 await page.getByRole('button',{name:/Camera setup & calibration/}).click()
 await page.getByLabel('Local video path',{exact:true}).fill(clip)
 await page.getByRole('button',{name:'Open video',exact:true}).click()
 await page.getByText('VIDEO CONNECTED').waitFor()
 await page.getByLabel('Import calibration JSON').setInputFiles(calibration)
 await page.getByRole('status').filter({hasText:'Imported calibration saved'}).waitFor()
 await page.getByRole('button',{name:'Start race',exact:true}).click()
 await page.waitForFunction(async()=>{
   const data=await (await fetch('/api/telemetry')).json()
   return data.telemetry.timestamp>.2 && data.telemetry.cars.length===4
 })
 const sample=await page.evaluate(async()=> (await fetch('/api/telemetry')).json())
 assert.equal(sample.diagnostics.mapped_cars,4)
 await page.getByRole('button',{name:'Pause',exact:true}).click()
 await page.getByLabel('Local video path',{exact:true}).fill(`${clip}.missing`)
 await page.getByRole('button',{name:'Open video',exact:true}).click()
 await page.getByRole('alert').filter({hasText:'Cannot open video'}).waitFor()
 assert.equal(await page.evaluate(async()=> (await (await fetch('/api/race')).json()).source),'video')
 await page.getByRole('button',{name:'Resume race',exact:true}).click()
 await page.waitForFunction(async()=> (await (await fetch('/api/telemetry')).json()).error?.includes('Video ended'),{},{timeout:30000})
 await page.getByRole('button',{name:'Reset',exact:true}).click()
 await page.getByText('VIDEO CONNECTED').waitFor()
 await page.getByRole('button',{name:'Start race',exact:true}).click()
 await page.waitForFunction(async()=> (await (await fetch('/api/telemetry')).json()).telemetry.cars.length===4)
 await page.locator('#source').selectOption('simulation')
 await page.getByText('SIMULATION CONNECTED').waitFor()
 assert.deepEqual(errors,[])
 await fs.writeFile('../verification/video-browser-results.json',JSON.stringify({passed:true,checks:['local video through browser','calibration JSON import','four detected tags','invalid replacement preserves source','end of video','reset and replay'],sample,errors},null,2))
 console.log('PASS: recorded camera input, import, failure recovery and replay')
} finally {await browser.close()}
