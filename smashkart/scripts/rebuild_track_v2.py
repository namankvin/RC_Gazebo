"""Rebuild Track 2 SK from the preserved, decoded Fusion display triangles.

The bridge connections below were reviewed against this specific CAD design.
They are not a generic method for deciding intersections in arbitrary maps.
Run from smashkart with PYTHONPATH=. .venv/bin/python scripts/rebuild_track_v2.py.
"""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'data/track-v2'
SIZE = np.array([1280, 1047])
DIMS = np.array([6.7056, 5.4864])


def build():
    triangles = np.load(SOURCE/'display-triangles.npz')['triangles_cm']
    low, high = triangles.min((0,1)), triangles.max((0,1))
    scale = np.r_[DIMS/(high-low)[:2], DIMS[0]/(high-low)[0]]
    mesh = (triangles-low)*scale
    mesh[:,:,:2] -= DIMS/2
    mesh[:,:,2] += .02
    output = bytearray(b'Track 2 SK Fusion display tessellation; metres Z-up'.ljust(80,b'\0'))
    output += struct.pack('<I',len(mesh))
    for triangle in mesh:
        normal = np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0])
        normal /= max(np.linalg.norm(normal),1e-20)
        output += struct.pack('<12fH',*normal,*triangle.ravel(),0)
    (ROOT/'models/track/meshes/track.stl').write_bytes(output)
    uv = (triangles[:,:,:2]-low[:2])/(high-low)[:2]
    uv[:,:,1] = 1-uv[:,:,1]
    mask = np.zeros((SIZE[1],SIZE[0]),np.uint8)
    for triangle in np.rint(uv*(SIZE-1)).astype(np.int32):
        cv2.fillConvexPoly(mask,triangle,255)
    # Isolated support/annotation specks are not part of the racing surface.
    count,labels,stats,_ = cv2.connectedComponentsWithStats(mask)
    if count<2:
        raise ValueError('No connected road surface was found.')
    road = 1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
    mask = np.where(labels==road,255,0).astype(np.uint8)
    cv2.imwrite(str(SOURCE/'map.png'),mask)
    skeleton = cv2.ximgproc.thinning(cv2.copyMakeBorder(mask,10,10,10,10,cv2.BORDER_CONSTANT,value=0))[10:-10,10:-10]
    # Remove the crossing region, trace its two loops, then connect opposite
    # branches through the bridge. Skeleton-only nearest turns would be wrong.
    cv2.circle(skeleton,(455,467),45,0,-1)
    ys,xs = np.where(skeleton)
    nodes = set(zip(xs,ys))
    def neighbors(point):
        x,y = point
        return [(x+dx,y+dy) for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
            if (x+dx,y+dy) in nodes and not(dx and dy and ((x+dx,y) in nodes or (x,y+dy) in nodes))]
    for _ in range(100):
        leaves = [p for p in nodes if len(neighbors(p))<2 and np.hypot(p[0]-455,p[1]-467)>55]
        if not leaves:
            break
        nodes.difference_update(leaves)
    def walk(start):
        points, previous, point = [],None,start
        while True:
            points.append(point)
            following = [q for q in neighbors(point) if q!=previous]
            if not following:
                return points
            if len(following)!=1 or len(points)>len(nodes):
                raise ValueError('Unexpected skeleton topology; review the CAD route before proceeding.')
            previous,point = point,following[0]
    def connection(a,b):
        return [tuple(p) for p in np.linspace(a,b,int(np.linalg.norm(np.array(a)-b))+1)[1:-1]]
    left,right = walk((443,511)),walk((498,483))
    if len(left)<2000 or len(right)<5000:
        raise ValueError('The complete two-loop track was not recovered.')
    route = np.array(left+connection(left[-1],right[0])+right+connection(right[-1],left[0]),float)
    weights = np.exp(-np.arange(-12,13)**2/32)
    weights /= weights.sum()
    route = sum(w*np.roll(route,k,axis=0) for k,w in zip(range(-12,13),weights)) / (SIZE-1)
    lengths = np.linalg.norm((np.roll(route,-1,axis=0)-route)*DIMS,axis=1)
    distances = np.r_[0,np.cumsum(lengths)]
    samples = np.arange(0,distances[-1],.035)
    points = np.column_stack([np.interp(samples,distances,np.r_[route[:,i],route[0,i]]) for i in range(2)])
    finish = int(np.argmin(np.linalg.norm((points-[.59,.041])*DIMS,axis=1)))
    points = np.roll(points,-finish,axis=0)
    if any(mask[y,x]==0 for x,y in np.rint(points*(SIZE-1)).astype(int)):
        raise ValueError('Centerline leaves the CAD road mask.')
    (SOURCE/'centreline.json').write_text(json.dumps(points.tolist(),indent=2)+'\n')
    config_path = ROOT/'smashkart/backend/config/track.json'
    config = json.loads(config_path.read_text())
    config.update(name='Track 2 SK',dimensions_m=DIMS.tolist(),centreline=points.tolist(),
        asset_source_image='data/track-v2/map.png',
        asset_provenance='Top-down projection of Track 2 SK Fusion display tessellation, fitted to the requested 22 x 18 ft footprint; centerline reviewed through the bridge.',
        simulation={'tag_height_m':.52,'lane_offset_m':.12,'camera_height_m':40})
    config_path.write_text(json.dumps(config,indent=2)+'\n')
    provenance = dict(source='track 2 SK.f3d',
        source_sha256=hashlib.sha256((SOURCE/'track 2 SK.f3d').read_bytes()).hexdigest(),
        geometry_source='Visible face triangles from embedded OGS Fusion display cache; not thumbnail geometry or partial ASM BREP tessellation.',
        reader='https://github.com/jfk-solutions/native-cad-viewer',reader_commit='76fd2ff5b1527518ed7b0a4a2145231803b0ba47',
        cad_units='centimeter',triangles=len(triangles),cad_min_cm=low.tolist(),cad_max_cm=high.tolist(),
        scale_m_per_cm=scale.tolist(),footprint_m=DIMS.tolist(),
        z_range_m=[float(mesh[:,:,2].min()),float(mesh[:,:,2].max())],centerline_points=len(points))
    (SOURCE/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    subprocess.run([sys.executable,'scripts/build_track_assets.py','--width-m','.35'],cwd=ROOT/'smashkart',check=True)
    print(json.dumps(provenance,indent=2))


if __name__ == '__main__':
    build()
