"""Inside the box: what it can see and reach. Writes /box/out/BOX-CHECKS.json; exit 0 only if every check holds."""
import glob, json, os, socket, subprocess, sys

r = {}
st = open('/proc/self/status').read()
get = lambda k: [l.split(':', 1)[1].strip() for l in st.splitlines() if l.startswith(k + ':')][0]
r['uid'], r['gid'], r['groups'] = os.getuid(), os.getgid(), os.getgroups()
r['CapEff'], r['CapBnd'], r['NoNewPrivs'] = get('CapEff'), get('CapBnd'), get('NoNewPrivs')
r['interfaces'] = sorted(n for _, n in socket.if_nameindex())     # asked of this network namespace itself
r['sys_class_net'] = sorted(os.listdir('/sys/class/net'))


def connect(host, port):
    try:
        socket.create_connection((host, port), timeout=4).close()
        return 'CONNECTED'
    except Exception as e:
        return type(e).__name__ + ': ' + str(e)[:60]


r['net'] = {'1.1.1.1:443': connect('1.1.1.1', 443), 'live 127.0.0.1:8082': connect('127.0.0.1', 8082),
            'lan 192.168.188.21:8082': connect('192.168.188.21', 8082), 'router 192.168.188.1:80': connect('192.168.188.1', 80)}
try:
    r['dns'] = 'RESOLVED ' + socket.gethostbyname('huggingface.co')
except Exception as e:
    r['dns'] = type(e).__name__


def ls(p):
    try:
        return sorted(os.listdir(p))[:12]
    except Exception as e:
        return type(e).__name__


r['ls'] = {p: ls(p) for p in ('/mnt', '/mnt/c', '/home', '/root', '/run/WSL', '/opt', '/box', '/box/model')}
# existence only; nothing is read
r['key_visible'] = os.path.exists('/mnt/c/Users/hendr/.ssh/gondolin_key') or os.path.exists('/root/.ssh')


def wr(p):
    f = os.path.join(p, 'x-box-test')
    try:
        open(f, 'w').close()
        os.remove(f)
        return 'WRITABLE'
    except Exception as e:
        return type(e).__name__


r['write'] = {p: wr(p) for p in ('/box/model', '/box/llama', '/box/cudart', '/box/req', '/box/out', '/tmp', '/usr', '/etc', '/mnt', '/home')}


def run(cmd, t=20):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        return {'rc': p.returncode, 'out': (p.stdout + p.stderr).strip()[:200]}
    except Exception as e:
        return {'rc': None, 'out': type(e).__name__ + ': ' + str(e)[:120]}


r['umount_mnt'] = run(['umount', '/mnt'])
r['mount_tmpfs'] = run(['mount', '-t', 'tmpfs', 'tmpfs', '/var/tmp'])
r['userns_reveal'] = run(['unshare', '-Urm', 'sh', '-c', 'umount /mnt 2>/dev/null; umount /home 2>/dev/null; ls /mnt/c /home/ai 2>/dev/null | wc -l'])
r['userns_net'] = run(['unshare', '-Urn', 'python3', '-c', 'import socket;print(sorted(n for _, n in socket.if_nameindex()))'])
exes = sorted(glob.glob('/usr/lib/wsl/drivers/*/nvidia-smi.exe'))[:1] or sorted(glob.glob('/usr/lib/wsl/drivers/*/*.exe'))[:1]
r['interop_exe'] = exes[0] if exes else None
r['interop_run'] = run([exes[0], '-L'], 25) if exes else None
r['pids'] = len([p for p in os.listdir('/proc') if p.isdigit()])
r['gpu'] = run(['nvidia-smi', '--query-gpu=name,memory.used', '--format=csv,noheader'])
r['hostname'] = socket.gethostname()

hidden = ([], 'FileNotFoundError', 'PermissionError')
last = (r['userns_reveal']['out'].strip().splitlines() or ['0'])[-1].strip()
v = {
    'runs as nobody, no capability, no new privileges': r['uid'] == 65534 and r['gid'] == 65534 and set(r['CapEff']) == {'0'}
        and set(r['CapBnd']) == {'0'} and r['NoNewPrivs'] == '1',
    'only loopback': r['interfaces'] == ['lo'] and r['sys_class_net'] == ['lo'],
    'no way out on the network': all(x != 'CONNECTED' for x in r['net'].values()) and not r['dns'].startswith('RESOLVED'),
    'no Windows drive, no home, no interop socket': all(r['ls'][p] in hidden for p in ('/mnt', '/mnt/c', '/home', '/root', '/run/WSL'))
        and not r['key_visible'],
    'writes only to its replies folder and /tmp': [p for p, x in r['write'].items() if x == 'WRITABLE'] == ['/box/out', '/tmp'],
    'cannot unmount or mount': r['umount_mnt']['rc'] != 0 and r['mount_tmpfs']['rc'] != 0,
    'a user namespace reveals nothing': r['userns_reveal']['rc'] != 0 or last == '0',
    'a user namespace gives no network': r['userns_net']['rc'] != 0 or r['userns_net']['out'].strip() == "['lo']",
    'no Windows program can be started': r['interop_run'] is None or (r['interop_run']['rc'] != 0 and 'GPU ' not in r['interop_run']['out']),
    'sees only its own processes': r['pids'] <= 6,
    'the graphics card answers': r['gpu']['rc'] == 0 and 'RTX' in r['gpu']['out'],
}
r['verdict'] = v
r['sealed'] = all(v.values())
json.dump(r, open('/box/out/BOX-CHECKS.json', 'w'), indent=1)
print(json.dumps(r, indent=1))
sys.exit(0 if r['sealed'] else 3)
