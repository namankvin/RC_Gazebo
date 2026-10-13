// Offline conversion only. No third-party reader code is bundled into the app.
// Usage: node scripts/decode_fusion_track.mjs input.f3d /path/to/cad-viewer-runtime.min.js output.json
import fs from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
const [input,runtime,output]=process.argv.slice(2)
if(!input||!runtime||!output) throw new Error('Provide input.f3d, reader runtime path and output.json')
const {Fusion}=await import(pathToFileURL(runtime).href)
const document=await Fusion.parseFusionDocument(new Uint8Array(await fs.readFile(input)))
const faces=document.ogsScenes.flatMap(scene=>scene.fusionPrimitives)
  .filter(primitive=>primitive.role==='faces' && primitive.visible)
if(!faces.length) throw new Error('No visible display faces in Fusion archive')
const triangles=[]
for(const face of faces){
  if(face.topology!=='triangle-list' || face.indices.length%3) throw new Error('Unsupported display topology')
  for(let i=0;i<face.indices.length;i+=3){
    const triangle=Array.from(face.indices.slice(i,i+3),index=>Array.from(face.positions.slice(index*3,index*3+3)))
    if(triangle.some(point=>point.length!==3 || point.some(value=>!Number.isFinite(value)))) throw new Error('Invalid display vertex')
    triangles.push(triangle)
  }
}
await fs.writeFile(output,JSON.stringify({triangles_cm:triangles})+'\n')
console.log(`Decoded ${triangles.length} visible display triangles; preserve the source archive and provenance.`)
await document.close()
