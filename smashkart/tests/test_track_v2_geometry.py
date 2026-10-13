import hashlib
import json
from pathlib import Path
import struct
import math
import xml.etree.ElementTree as ET
import numpy as np
from backend.main import PATH, TRACK

ROOT = Path(__file__).resolve().parents[2]


def test_new_mesh_matches_preserved_cad_tessellation_and_scale():
    source = ROOT/'data/track-v2'
    metadata = json.loads((source/'provenance.json').read_text())
    assert hashlib.sha256((source/'track 2 SK.f3d').read_bytes()).hexdigest()==metadata['source_sha256']
    raw = np.load(source/'display-triangles.npz')['triangles_cm']
    data = (ROOT/'models/track/meshes/track.stl').read_bytes()
    count = struct.unpack_from('<I',data,80)[0]
    assert count==len(raw)==3258 and len(data)==84+50*count
    triangles = np.array([struct.unpack_from('<12fH',data,84+50*i)[3:12] for i in range(count)]).reshape(-1,3,3)
    expected = (raw-np.array(metadata['cad_min_cm']))*metadata['scale_m_per_cm']
    expected[:,:,:2]-=np.array(metadata['footprint_m'])/2
    expected[:,:,2]+=.02
    np.testing.assert_allclose(triangles,expected,atol=2e-7)
    np.testing.assert_allclose(triangles.max((0,1))[:2]-triangles.min((0,1))[:2],[6.7056,5.4864],atol=1e-6)
    assert triangles[:,:,2].max()<TRACK['simulation']['tag_height_m']<TRACK['camera_height_m']
    visual = ET.parse(ROOT/'models/track/model.sdf').find('.//visual')
    assert visual.findtext('pose')=='0 0 0 0 0 0'
    assert visual.findtext('geometry/mesh/scale')=='1 1 1'


def test_new_route_uses_complete_cad_mask_and_ordered_crossing():
    assert TRACK['name']==PATH.asset_manifest['name']=='Track 2 SK'
    assert len(PATH.points)==1244
    assert all(PATH.contains(x,y) for x,y in PATH.points)
    assert 43<PATH.length<44
    # Both visits at the physical crossing must exist, far apart along the route.
    cross=np.array([455/1279,467/1046])
    nearby=PATH.cumulative[:-1][np.linalg.norm((PATH.points-cross)*PATH.dimensions,axis=1)<.08]
    assert len(nearby)>2 and nearby.max()-nearby.min()>.25


def test_generated_camera_fits_track_and_keeps_static_camera_unchanged(tmp_path):
    from scripts.run_gazebo_race import build_world, camera_geometry, TAG_HEIGHT
    for scenario in ('steady','overtakes'):
        filename = tmp_path/f'{scenario}.sdf'
        build_world([{'id':1,'aruco_id':1}],filename,scenario)
        world = ET.parse(filename).getroot().find('world')
        camera = world.find("model[@name='overhead_camera']")
        width,height,fov,altitude = camera_geometry(scenario)
        assert float(camera.findtext('pose').split()[2])==altitude==40
        horizontal_span = 2*(altitude-TAG_HEIGHT)*math.tan(fov/2)
        assert horizontal_span>PATH.dimensions[0]+.5
        assert horizontal_span*height/width>PATH.dimensions[1]+.3
        assert camera.findtext('link/sensor/camera/image/width')==str(width)
    static_camera = ET.parse(ROOT/'worlds/track_world.sdf').find(".//model[@name='overhead_camera']/pose")
    assert float(static_camera.text.split()[2])==3.6576
