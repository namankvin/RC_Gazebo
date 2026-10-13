"""Start a complete native Gazebo camera race and its website with one command."""
import argparse
import json
import os
import platform
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def request(url, route, post=False):
    req = urllib.request.Request(url+route, method='POST' if post else 'GET')
    with urllib.request.urlopen(req, timeout=3) as response:
        return json.load(response)


def node_environment(environment):
    """Avoid mixing Rosetta Node with this Mac's ARM Rollup dependencies."""
    architecture = {'arm64': 'arm64', 'aarch64': 'arm64', 'x86_64': 'x64', 'AMD64': 'x64'}.get(platform.machine())
    candidates = [Path(shutil.which('node') or '/missing/node')]
    candidates += sorted((Path.home()/'.nvm/versions/node').glob('*/bin/node'), reverse=True)
    for candidate in candidates:
        try:
            info = json.loads(subprocess.check_output([str(candidate), '-p',
                'JSON.stringify({arch:process.arch,version:process.versions.node})'], text=True))
        except (OSError, subprocess.CalledProcessError, json.JSONDecodeError):
            continue
        if info['arch'] == architecture and int(info['version'].split('.')[0]) >= 22 and (candidate.parent/'npm').exists():
            environment['PATH'] = str(candidate.parent)+os.pathsep+environment['PATH']
            print(f"Using Node {info['version']} ({info['arch']}): {candidate}", flush=True)
            return
    raise RuntimeError('Install native Node.js 22 or newer with npm; the Node and Rollup architectures must match.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--gui', action='store_true', help='Also open the native Gazebo 3D window.')
    parser.add_argument('--no-open', action='store_true', help='Print the URL without opening a browser.')
    parser.add_argument('--scenario', choices=('overtakes', 'steady'), default='overtakes')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('port must be between 1 and 65535')
    for tool in ('npm', 'gz'):
        if not shutil.which(tool):
            parser.error(f'{tool} is missing from PATH. See SIMULATION.md.')
    try:
        with socket.socket() as probe:
            # Match uvicorn: recently closed connections must not block restart.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(('127.0.0.1', args.port))
    except OSError as exc:
        parser.error(f'Port {args.port} is unavailable ({exc}). Stop its server or choose --port 8010.')
    try:
        from gz.transport13 import Node  # noqa: F401
        from gz.msgs10.pose_pb2 import Pose  # noqa: F401
    except ImportError:
        parser.error('Matching native Gazebo Python bindings are missing. See SIMULATION.md.')
    # An independent partition and generated profile protect other worlds/calibrations.
    environment = os.environ.copy()
    environment['GZ_IP'] = '127.0.0.1'
    environment['GZ_PARTITION'] = f'smashkart-watch-{args.port}'
    environment['PYTHONPATH'] = str(ROOT)+os.pathsep+environment.get('PYTHONPATH', '')
    node_environment(environment)
    os.environ.pop('SMASHKART_CALIBRATION', None)
    from backend.main import CARS, PATH
    from run_gazebo_race import prepare_demo
    generated, _ = prepare_demo(CARS, PATH, args.scenario)
    environment['SMASHKART_CALIBRATION'] = str(generated/'calibration.json')
    subprocess.run(['npm', 'run', 'build'], cwd=ROOT/'frontend', env=environment, check=True)
    url = f'http://127.0.0.1:{args.port}'
    logs = ROOT/'verification'
    backend_log = (logs/'simulation-backend.log').open('w')
    world_log = (logs/'simulation-world.log').open('w')
    gui_log = (logs/'simulation-gui.log').open('w')
    processes = []
    try:
        backend = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.main:app',
            '--host', '127.0.0.1', '--port', str(args.port)], cwd=ROOT, env=environment,
            stdout=backend_log, stderr=subprocess.STDOUT)
        processes.append(backend)
        deadline = time.monotonic()+30
        while True:
            if backend.poll() is not None:
                raise RuntimeError('Website server exited; see verification/simulation-backend.log')
            try:
                request(url, '/api/race')
                break
            except (OSError, urllib.error.URLError):
                if time.monotonic()>deadline:
                    raise RuntimeError('Website did not become ready.')
                time.sleep(.2)
        driver = subprocess.Popen([sys.executable, 'scripts/run_gazebo_race.py', '--backend', url,
            '--partition', environment['GZ_PARTITION'], '--scenario', args.scenario, '--seconds', '86400'],
            cwd=ROOT, env=environment, stdout=world_log, stderr=subprocess.STDOUT)
        processes.append(driver)
        print('Starting native Gazebo and its overhead camera…', flush=True)
        deadline = time.monotonic()+60
        while 'Gazebo race camera ready.' not in (logs/'simulation-world.log').read_text():
            if driver.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError('Gazebo did not become ready; see verification/simulation-world.log')
            time.sleep(.2)
        request(url, '/api/source/gazebo', post=True)
        deadline = time.monotonic()+20
        while True:
            data = request(url, '/api/telemetry')
            if data['connected'] and data['diagnostics'].get('mapped_cars') == len(CARS):
                break
            if driver.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError('Expected four calibrated tag detections before starting the race.')
            time.sleep(.2)
        request(url, '/api/race/start', post=True)
        if args.gui:
            processes.append(subprocess.Popen(['gz', 'sim', '-g'], cwd=ROOT, env=environment,
                stdout=gui_log, stderr=subprocess.STDOUT))
        print(f'\nSIMULATION READY: {url}/?view=camera\n'
              f'Scenario: {args.scenario}. Watch the timing tower as cars pass.\n'
              'Four native Gazebo tags → camera → OpenCV → checkpoints/laps → leaderboard.\n'
              'Use Camera / Track map, Pause, Resume race and Reset on the website.\n'
              'Allow about 60 seconds for every car to complete a validated lap.\n'
              'Ctrl+C stops this launcher, the website and its Gazebo world.\n', flush=True)
        if not args.no_open:
            webbrowser.open(url+'/?view=camera')
        while True:
            if backend.poll() is not None or driver.poll() is not None:
                raise RuntimeError('A simulation service exited; inspect verification/simulation-*.log')
            time.sleep(.5)
    finally:
        # Interrupt the driver first so its finally block stops the native world.
        for process in reversed(processes):
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        for log in (backend_log, world_log, gui_log):
            log.close()


if __name__ == '__main__':
    def stop(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    try:
        main()
    except KeyboardInterrupt:
        print('\nSimulation stopped.', flush=True)
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Simulation failed: {exc}', file=sys.stderr)
        sys.exit(1)
