"""Native Gazebo camera demo with kinematic ArUco-tagged cars (no vehicle physics)."""
import argparse
import json
import math
import multiprocessing
import os
import signal
from pathlib import Path
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET
import cv2

ROOT = Path(__file__).resolve().parents[1]


def element(parent, name, text=None):
    child = ET.SubElement(parent, name)
    if text is not None: child.text = str(text)
    return child


def box(parent, name, pose, size, color):
    visual = element(parent, 'visual'); visual.set('name', name)
    element(visual, 'pose', pose)
    element(element(element(visual, 'geometry'), 'box'), 'size', size)
    material = element(visual, 'material')
    for field in ('ambient', 'diffuse', 'emissive'): element(material, field, color)


def build_world(cars, output, scenario='steady'):
    tree = ET.parse(ROOT.parent / 'worlds/track_world.sdf')
    world = tree.getroot().find('world'); world.set('name', 'smashkart_race_world')
    overtakes = scenario == 'overtakes'
    width,height,fov,camera_height = camera_geometry(scenario)
    camera = world.find(".//sensor[@type='camera']/camera")
    camera.find('horizontal_fov').text = str(fov)
    camera.find('image/width').text = str(width)
    camera.find('image/height').text = str(height)
    pose = world.find("model[@name='overhead_camera']/pose")
    values = pose.text.split(); values[2] = str(camera_height); pose.text = ' '.join(values)
    camera.find('clip/far').text = str(max(50,camera_height+10))
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    for car in cars:
        model = element(world, 'model'); model.set('name', f"kart_{car['id']}")
        element(model, 'static', 'true')
        element(model, 'pose', f"0 0 {TAG_HEIGHT} 0 0 0")
        link = element(model, 'link'); link.set('name', 'tag_link')
        board, cell = (.20, .16/6) if overtakes else (.43, .055)
        box(link, 'white_board', '0 0 -0.005 0 0 0', f'{board} {board} .01', '1 1 1 1')
        marker = cv2.aruco.generateImageMarker(dictionary, car['aruco_id'], 6)
        for row in range(6):
            for col in range(6):
                if marker[row, col] == 0:
                    box(link, f'cell_{row}_{col}', f'{(col-2.5)*cell} {(2.5-row)*cell} .001 0 0 0',
                        f'{cell} {cell} .002', '0 0 0 1')
    tree.write(output, encoding='unicode', xml_declaration=True)


TAG_HEIGHT = json.loads((ROOT/'backend/config/track.json').read_text()).get('simulation',{}).get('tag_height_m',.4)


def camera_geometry(scenario):
    settings = json.loads((ROOT/'backend/config/track.json').read_text()).get('simulation',{})
    width,height,fov = (1600,1280,1.75) if scenario=='overtakes' else (1280,720,2.1)
    camera_height = settings.get('camera_height_m',3.6576)
    if 'camera_height_m' in settings:
        view_width = 7.6 if scenario=='overtakes' else 10.8
        fov = 2*math.atan(view_width/(2*(camera_height-TAG_HEIGHT)))
    return width,height,fov,camera_height


def prepare_demo(cars, path, scenario='steady'):
    generated = ROOT/'data/generated/gazebo-race'
    generated.mkdir(parents=True, exist_ok=True)
    build_world(cars, generated/'world.sdf', scenario)
    # Virtual pinhole calibration at the tag plane; not physical calibration.
    width,height,fov,camera_height = camera_geometry(scenario)
    focal = width/(2*math.tan(fov/2))
    scale = focal/(camera_height-TAG_HEIGHT-.002)
    left, top = width/2-path.dimensions[0]*scale/2, height/2-path.dimensions[1]*scale/2
    calibration = dict(camera_points=[[left,top],[width-left,top],[width-left,height-top],[left,height-top]],
        track_points=[[0,0],[1,0],[1,1],[0,1]],frame_size=[width,height])
    (generated/'calibration.json').write_text(json.dumps(calibration,indent=2)+'\n')
    return generated, calibration


def pose_worker(commands, replies, partition):
    # Separate process: synchronous native requests must not block Python camera
    # callbacks on the same transport dispatch thread/GIL.
    os.environ['GZ_IP'], os.environ['GZ_PARTITION'] = '127.0.0.1', partition
    from gz.transport13 import Node
    from gz.msgs10.pose_pb2 import Pose
    from gz.msgs10.boolean_pb2 import Boolean
    node = Node()
    while True:
        positions = commands.get()
        if positions is None: return
        success = True
        for car_id, x, y, yaw in positions:
            pose = Pose(); pose.name = f'kart_{car_id}'
            pose.position.x, pose.position.y, pose.position.z = x, y, TAG_HEIGHT
            pose.orientation.w = math.cos(yaw/2)
            pose.orientation.z = math.sin(yaw/2)
            ok, result = node.request('/world/smashkart_race_world/set_pose',pose,Pose,Boolean,1000)
            if not ok or not result.data:
                success = False; break
        replies.put(success)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=float, default=65)
    parser.add_argument('--partition', default='smashkart-race')
    parser.add_argument('--backend', help='Optional URL: synchronize motion with its Gazebo race clock.')
    parser.add_argument('--scenario', choices=('steady', 'overtakes'), default='steady')
    parser.add_argument('--verify', action='store_true', help='Require camera detections and validated laps.')
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or args.seconds <= 0: parser.error('seconds must be positive')
    os.environ['GZ_IP'] = '127.0.0.1'
    os.environ['GZ_PARTITION'] = args.partition
    os.environ['GZ_SIM_RESOURCE_PATH'] = str(ROOT.parent/'models')
    # Set transport environment before importing native bindings.
    from backend.main import CARS, PATH
    from backend.inputs.gazebo_input import GazeboInput
    from backend.inputs.vision_demo import VisionDemoInput
    from backend.race.race_engine import RaceEngine
    from backend.inputs.overtake_demo import OvertakeDemoInput
    generated, calibration = prepare_demo(CARS, PATH, args.scenario)
    source = GazeboInput(CARS,calibration)
    context = multiprocessing.get_context('spawn')
    commands, replies = context.Queue(), context.Queue()
    worker = context.Process(target=pose_worker,args=(commands,replies,args.partition),daemon=True)
    worker.start()
    def make_simulator():
        return OvertakeDemoInput(CARS,PATH) if args.scenario == 'overtakes' else VisionDemoInput(CARS,PATH).simulator
    simulator = make_simulator()
    engine = RaceEngine(CARS,PATH)
    log = (ROOT/'verification/gazebo-race.log').open('w')
    process = subprocess.Popen(['gz','sim','-r','-s',str(generated/'world.sdf')],stdout=log,stderr=subprocess.STDOUT)
    def move(positions):
        commands.put([(car.id,float((car.x-.5)*PATH.dimensions[0]),float((.5-car.y)*PATH.dimensions[1]),
            -math.radians(car.heading) if args.scenario == 'overtakes' else 0) for car in positions])
        return replies.get(timeout=10)
    try:
        deadline = time.monotonic()+30
        initial = simulator.read(0,0)
        while time.monotonic()<deadline:
            if process.poll() is not None: raise RuntimeError('Gazebo exited; see verification/gazebo-race.log')
            if move(initial.cars):
                time.sleep(.2); source.read(0,0)
                if source.connected and source.frame_jpeg: break
            time.sleep(.1)
        else: raise RuntimeError('Gazebo camera/service did not become ready.')
        print(f'Gazebo race camera ready. Partition: {args.partition}. Calibration: {generated / "calibration.json"}',flush=True)
        begin = previous_wall = time.monotonic()
        race_time, previous_race = 0.0, 0.0
        seen, moving, frames = set(), set(), 0
        first_positions = {}
        while time.monotonic()-begin < args.seconds:
            started = time.monotonic()
            dt = min(.1,started-previous_wall); previous_wall=started
            if args.backend:
                with urllib.request.urlopen(args.backend.rstrip('/')+'/api/race',timeout=2) as response:
                    state=json.load(response)
                if state['source']=='gazebo':
                    if state['race_time']<previous_race:
                        simulator=make_simulator()
                    race_time=state['race_time']; dt=max(0,race_time-previous_race)
                    previous_race=race_time
                else: dt=0
            else: race_time += dt
            truth=simulator.read(race_time,dt)
            if not move(truth.cars) and not move(truth.cars):
                raise RuntimeError('Gazebo pose service failed after retry.')
            telemetry=source.read(race_time,dt)
            engine.update(telemetry)
            if telemetry.cars:
                frames+=1
                for car in telemetry.cars:
                    seen.add(car.id)
                    if car.id in first_positions and math.hypot(car.x-first_positions[car.id][0],car.y-first_positions[car.id][1])>.05:
                        moving.add(car.id)
                    first_positions.setdefault(car.id,(car.x,car.y))
                camera_output = generated/'camera.jpg' if args.backend else ROOT/'verification/gazebo-race-camera.jpg'
                camera_output.write_bytes(source.frame_jpeg)
            time.sleep(max(.001,.05-(time.monotonic()-started)))
        rows=engine.snapshot()
        result=dict(partition=args.partition,scenario=args.scenario,seconds=args.seconds,detected_ids=sorted(seen),moving_ids=sorted(moving),
            frames_with_detections=frames,cars=rows,kinematic=True,vehicle_physics=False)
        report = generated/'browser-run-results.json' if args.backend else ROOT/'verification/gazebo-race-results.json'
        report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)
        if args.verify:
            assert seen==moving=={c['id'] for c in CARS},'Not all four tagged cars detected moving.'
            assert all(car['lap']>=1 for car in rows),'Not all four cars completed a validated lap.'
    finally:
        commands.put(None); worker.join(timeout=2)
        if worker.is_alive(): worker.terminate(); worker.join()
        source.close(); process.terminate()
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired: process.kill();process.wait()
        log.close()


if __name__ == '__main__':
    def stop(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    try:
        main()
    except KeyboardInterrupt:
        print('Gazebo race stopped.', flush=True)
