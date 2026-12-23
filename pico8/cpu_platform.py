#!/usr/bin/env python3
"""Build separately pinned os20/os25 simulators without replacing the frozen os25 inputs.

Runtime platforms (runtimes/*.json, e.g. rt95-os20) use the imported RTL tree and
the netlists fitted into a published runtime. `os20` is the historical 90 MHz
model generated from the frozen OS 8318f25 inputs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run as base
import runtimes

HISTORICAL = 'os20'


def names():
    return [HISTORICAL, *runtimes.platforms()]


def directory(name):
    return ROOT / 'build/platforms' / name


def identity(name):
    """The clock and scanout cadence every case on this platform must record."""
    if name == HISTORICAL:
        return 90000000, 2858
    clock_hz = runtimes.platforms()[name][2]['clock_hz']
    return clock_hz, runtimes.scan_period(clock_hz)


def netlist(name):
    if name == HISTORICAL:
        return directory(name) / 'vendor/VexiiRiscv/VexiiRiscv_os20.v'
    runtime, _, entry = runtimes.platforms()[name]
    return runtimes.tree(runtime) / runtimes.NETLIST_DIR / entry['netlist']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(name):
    base.verify_inputs()
    platform = directory(name)
    if name != HISTORICAL:
        runtimes.verify(runtimes.platforms()[name][0])
        platform.mkdir(parents=True, exist_ok=False)
        return
    platform.mkdir(parents=True, exist_ok=False)
    vendor = ROOT / 'inputs/os/src/fpga/vendor/vexriscv'
    target = platform / 'vendor'
    shutil.copytree(vendor, target, ignore=shutil.ignore_patterns('VexiiRiscv'))
    cpu = target / 'VexiiRiscv'
    lock = json.loads((ROOT / 'cpu-lock.json').read_text())
    for source_name, expected in lock['files'].items():
        source = vendor / 'VexiiRiscv' / source_name
        if sha(source) not in (expected['sha256'], expected.get('upstream_sha256')):
            raise ValueError('Locked CPU source changed: ' + source_name)
        dest = cpu / source_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
    with (platform / 'cpu-generation.log').open('x') as log:
        subprocess.run([*container(name), 'bash', 'build/platforms/os20/vendor/generate_vexii.sh', 'os20'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)


def container(name):
    endpoint = os.environ.get('HARNESS_DOCKER_HOST',
                 'unix://' + str(Path.home() / '.config/colima/default/docker.sock'))
    home = f'/work/build/platforms/{name}/toolcache'
    env = ['-e', 'HOME=' + home, '-e', 'SBT_OPTS=-Duser.home=' + home]
    if name != HISTORICAL:
        env += ['-e', f'HARNESS_OS=/work/runtimes/{runtimes.platforms()[name][0]}/os']
    return ['docker', '--config', str(ROOT / 'build/docker-config'), '-H', endpoint,
            'run', '--rm', '-v', str(ROOT) + ':/work', '-w', '/work',
            *env, base.IMAGE]


def compile_rtl(name, jobs):
    import harness
    import fullframe.rtl as frames
    platform, cpu = directory(name), netlist(name)
    clock_hz, scan_period = identity(name)
    if name == HISTORICAL:
        variant, refresh = 'os20', 660
        provenance = ('os20 configuration pinned to frozen OS 8318f25; exact shipped bitstream '
                      'source equivalence unproven')
    else:
        runtime, lock, entry = runtimes.platforms()[name]
        variant, refresh = entry['variant'], entry.get('refresh_interval')
        provenance = (f"{entry['variant']} RTL and fitted CPU netlist of {runtime} "
                      f"({entry['cpu']}); FPGA timing and OS services not modeled")
    harness.rtl(jobs, variant=variant, dest=platform / 'leaf', cpu=cpu, mhz=clock_hz // 1000000)
    frames.rtl(jobs, dest=platform / 'rtl', leaf=platform / 'leaf', cpu=cpu)
    leaf = json.loads((platform / 'leaf/rtl.json').read_text())
    if refresh is not None and leaf['sdram_parameters']['REFRESH_INTERVAL'] != refresh:
        raise ValueError('Wrong refresh cadence for ' + name)
    # Runtime sources are pinned by the committed lock and checked by runtimes.verify.
    sources = {str(p.relative_to(platform)): sha(p) for p in
               (platform / 'vendor').rglob('*') if p.is_file() and
               not any(x in p.parts for x in ('target', '.bloop', '.metals'))}
    manifest = dict(name=name, clock_hz=clock_hz, scan_period=scan_period,
        cpu_sha256=sha(cpu), simulator_sha256=sha(platform / 'rtl/obj/Vtb_system'),
        frozen_input_manifest_sha256=sha(ROOT / 'input-manifest.json'),
        cpu_lock_sha256=sha(ROOT / 'cpu-lock.json'), sources=sources,
        rtl=leaf, provenance=provenance)
    if name != HISTORICAL:
        manifest['runtime_lock_sha256'] = sha(runtimes.LOCKS / (runtime + '.json'))
    (platform / 'platform.json').write_text(json.dumps(manifest, indent=2) + '\n')


def checked(name=HISTORICAL):
    platform = directory(name)
    clock_hz, scan_period = identity(name)
    manifest = json.loads((platform / 'platform.json').read_text())
    if (manifest['name'], manifest['clock_hz'], manifest['scan_period']) != (name, clock_hz, scan_period):
        raise ValueError('Invalid platform identity: ' + name)
    for source, digest in manifest['sources'].items():
        if sha(platform / source) != digest:
            raise ValueError('Platform source changed: ' + source)
    if sha(platform / 'rtl/obj/Vtb_system') != manifest['simulator_sha256']:
        raise ValueError('Platform simulator changed')
    if sha(netlist(name)) != manifest['cpu_sha256']:
        raise ValueError('Platform CPU netlist identity changed')
    for source, field in [('top.v', 'wrapper_sha256'), ('main.cpp', 'runner_sha256'),
                        ('io_sdram_pocket_test.v', 'controller_twin_sha256')]:
        if sha(platform / 'leaf' / source) != manifest['rtl'][field]:
            raise ValueError('Platform RTL source changed: ' + source)
    frame = json.loads((platform / 'rtl/rtl.json').read_text())
    if (frame['simulator_sha256'] != manifest['simulator_sha256'] or
        frame['source_sha256'] != sha(platform / 'rtl/main.cpp') or
        frame['leaf_rtl_sha256'] != sha(platform / 'leaf/rtl.json') or
        json.loads((platform / 'leaf/rtl.json').read_text()) != manifest['rtl']):
        raise ValueError('Platform frame replay provenance changed')
    if sha(ROOT / 'input-manifest.json') != manifest['frozen_input_manifest_sha256']:
        raise ValueError('Platform frozen input identity changed')
    if sha(ROOT / 'cpu-lock.json') != manifest['cpu_lock_sha256']:
        raise ValueError('Platform CPU lock changed')
    if name != HISTORICAL:
        runtime = runtimes.platforms()[name][0]
        runtimes.verify(runtime)
        if sha(runtimes.LOCKS / (runtime + '.json')) != manifest['runtime_lock_sha256']:
            raise ValueError('Runtime lock changed; rebuild the platform')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build', 'rtl', 'verify', '_rtl'])
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--platform', choices=names(), default=runtimes.CURRENT_OS20)
    args = parser.parse_args()
    name, platform = args.platform, directory(args.platform)
    if args.action == 'verify':
        base.verify_inputs()
        checked(name)
        print('PASS', name, 'platform hashes')
        return
    if (platform / 'platform.json').exists():
        raise ValueError('Preserve completed platform evidence; do not replace its simulator')
    if args.action == '_rtl':
        compile_rtl(name, args.jobs)
        return
    if args.action == 'build':
        prepare(name)
    index = 0
    log_path = platform / 'rtl-build.log'
    while log_path.exists():
        index += 1
        log_path = platform / f'rtl-build-{index}.log'
    with log_path.open('x') as log:
        subprocess.run([*container(name), 'python3', 'pico8/cpu_platform.py', '_rtl', '--platform', name,
                        '--jobs', str(args.jobs)],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    checked(name)
    base.verify_inputs()
    print('PASS', name, 'platform build', platform)


if __name__ == '__main__':
    main()
