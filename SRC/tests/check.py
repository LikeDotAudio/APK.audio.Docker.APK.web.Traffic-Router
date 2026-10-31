"""Send every row of routes.tsv to the gateway and compare what came back.

Run by run.sh in a container on the test network, where `apk.local` and
`apk-sound.local` are the gateway. A row is
    site  method  path  auth  status  upstream  seen  [Header: value]
`auth` y sends the test credential; `upstream` is the stub that must answer
(`-`: none, e.g. a 401, a redirect or a gateway-made 404); `seen` is the path
that stub must have received, or for a 3xx the Location (`-`: not checked).
Every response below 400 must carry Origin-Agent-Cluster: ?1 (the
gateway's own 401/502 error pages are not documents and do not). Exit 0 all pass, 1 any fail.
"""
import base64
import http.client
import json
import ssl
import sys
import time

SITES = {'apk': 'apk.local', 'sound': 'apk-sound.local'}
CREDENTIAL = 'Basic ' + base64.b64encode(b'apk:route-test').decode()
CONTEXT = ssl._create_unverified_context()


def request(host, method, path, auth):
    conn = http.client.HTTPSConnection(host, 443, context=CONTEXT, timeout=10)
    headers = {'Authorization': CREDENTIAL} if auth else {}
    body = b'{}' if method in ('POST', 'PUT') else None
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response, data


def wait_ready():
    for _ in range(60):
        try:
            request('apk.local', 'GET', '/', False)
            return
        except OSError:
            time.sleep(0.5)
    sys.exit('gateway never answered on apk.local:443')


def main(table):
    wait_ready()
    failures = total = 0
    for line in open(table, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        cols = line.rstrip('\n').split('\t')
        site, method, path, auth, status, upstream, seen = cols[:7]
        want_header = cols[7] if len(cols) > 7 else ''
        total += 1
        response, data = request(SITES[site], method, path, auth == 'y')
        got_upstream = response.getheader('X-Stub-Upstream') or '-'
        problems = []
        if response.status != int(status):
            problems.append(f'status {response.status} != {status}')
        if got_upstream != upstream:
            problems.append(f'upstream {got_upstream} != {upstream}')
        if seen != '-':
            if 300 <= response.status < 400:
                got_seen = response.getheader('Location')
            else:
                try:
                    got_seen = json.loads(data or b'{}').get('path')
                except ValueError:
                    got_seen = None
            if got_seen != seen:
                problems.append(f'seen {got_seen!r} != {seen!r}')
        if want_header:
            name, _, value = want_header.partition(': ')
            if response.getheader(name) != value:
                problems.append(f'{name} {response.getheader(name)!r} != {value!r}')
        if response.status < 400 and response.getheader('Origin-Agent-Cluster') != '?1':
            problems.append('no Origin-Agent-Cluster: ?1')
        mark = 'FAIL' if problems else 'ok  '
        print(f'{mark} {site:5} {method:7} {path} -> {response.status} {got_upstream}'
              + (f'   [{"; ".join(problems)}]' if problems else ''))
        failures += bool(problems)
    print(f'{total - failures}/{total} routes as expected')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
