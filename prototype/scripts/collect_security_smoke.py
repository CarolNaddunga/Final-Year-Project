"""Run three loopback HTTP services and collect controlled research traffic.

Standard library only. This is an auditable collection smoke test, not a model
benchmark. Credentials and order contents are fictional and held in memory.
"""
import argparse
import csv
import hashlib
import json
import random
import secrets
import threading
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def call(url, method='GET', body=None, headers=None):
    payload = None if body is None else json.dumps(body).encode()
    request = Request(url, data=payload, method=method, headers=headers or {})
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.loads(response.read())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        size = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(size)) if size else {}
        status, result = self.server.dispatch(self.command, self.path, body, self.headers)
        encoded = json.dumps(result).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def serve(dispatch):
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    server.dispatch = dispatch
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f'http://127.0.0.1:{server.server_port}'


def write_csv(path, rows):
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def collect(output, seed=17, runs=6):
    output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)
    accounts, tokens, orders = {}, {}, {}
    events, outcomes, ledger = [], [], []
    lock = threading.Lock()
    servers = []

    def auth(method, path, body, headers):
        if method == 'POST' and path == '/login':
            user = body.get('user')
            if user in accounts and secrets.compare_digest(str(body.get('password', '')), accounts[user]):
                token = secrets.token_hex(24)
                tokens[token] = user
                return 200, {'token': token}
            return 401, {'error': 'invalid_credentials'}
        if method == 'GET' and path == '/identity':
            user = tokens.get(headers.get('Authorization', '').removeprefix('Bearer '))
            return (200, {'user': user}) if user else (401, {'error': 'unauthenticated'})
        return 404, {'error': 'unknown_route'}

    try:
        server, thread, auth_url = serve(auth)
        servers.append((server, thread))

        def order_service(method, path, body, headers):
            status, identity = call(auth_url + '/identity', headers={'Authorization': headers.get('Authorization', '')})
            if status != 200:
                return status, identity
            if method != 'GET' or not path.startswith('/orders/'):
                return 404, {'error': 'unknown_route'}
            order = orders.get(path.rsplit('/', 1)[-1])
            if order is None:
                return 404, {'error': 'missing_order'}
            if order['owner'] != identity['user']:
                return 403, {'error': 'forbidden'}
            return 200, {'item': order['item']}

        server, thread, order_url = serve(order_service)
        servers.append((server, thread))

        def gateway(method, path, body, headers):
            with lock:
                event_id = secrets.token_hex(12)
                sequence = len(events)
                service = 'auth' if path == '/login' else 'orders'
                events.append(dict(event_id=event_id, run_id=headers.get('X-Run'),
                    session_id=headers.get('X-Session'), ingress_sequence=sequence,
                    ingress_time_ns=time.time_ns(), method=method,
                    route='/orders/{id}' if path.startswith('/orders/') else path,
                    service=service))
            destination = auth_url if service == 'auth' else order_url
            status, result = call(destination + path, method, body if method == 'POST' else None,
                                  {'Authorization': headers.get('Authorization', '')})
            with lock:
                outcomes.append(dict(event_id=event_id, status=status, completion_time_ns=time.time_ns()))
            return status, dict(result, event_id=event_id)

        server, thread, gateway_url = serve(gateway)
        servers.append((server, thread))
        for run in range(runs):
            run_id = f'run_{run:03d}'
            users = [secrets.token_hex(8) for _ in range(2)]
            order_ids = [secrets.token_hex(8) for _ in users]
            for user, order_id in zip(users, order_ids):
                accounts[user] = secrets.token_hex(12)
                orders[order_id] = {'owner': user, 'item': 'Research notebook'}
            for index, user in enumerate(users):
                headers = {'X-Run': run_id, 'X-Session': secrets.token_hex(12)}
                status, result = call(gateway_url + '/login', 'POST',
                                     {'user': user, 'password': accounts[user]}, headers)
                assert status == 200
                ledger.append(dict(event_id=result['event_id'], action='legitimate_login', actor=user,
                                   resource_owner='', label=0, expected_status=200, policy_violation=0))
                headers['Authorization'] = 'Bearer ' + result['token']
                actions = ['own_order'] * 8 + ['foreign_order'] * 3 + ['missing_order']
                rng.shuffle(actions)
                for action in actions:
                    resource = order_ids[index]
                    if action == 'foreign_order':
                        resource = order_ids[1-index]
                    elif action == 'missing_order':
                        resource = secrets.token_hex(8)
                    owner = orders.get(resource, {}).get('owner', '')
                    label = int(action == 'foreign_order')
                    expected = 403 if label else (404 if action == 'missing_order' else 200)
                    status, result = call(gateway_url + '/orders/' + resource, headers=headers)
                    ledger.append(dict(event_id=result['event_id'], action=action, actor=user,
                        resource_owner=owner, label=label, expected_status=expected,
                        policy_violation=int(bool(owner) and owner != user and status == 200)))
                    assert status == expected, (action, status)
    finally:
        for server, thread in reversed(servers):
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    ids = [row['event_id'] for row in events]
    assert len(ids) == len(set(ids))
    assert set(ids) == {r['event_id'] for r in ledger} == {r['event_id'] for r in outcomes}
    by_id = {r['event_id']: r for r in ledger}
    outcome_by_id = {r['event_id']: r for r in outcomes}
    for event in events:
        record = by_id[event['event_id']]
        assert outcome_by_id[event['event_id']]['status'] == record['expected_status']
        if record['action'] in ('own_order', 'foreign_order'):
            assert record['label'] == int(record['actor'] != record['resource_owner'])
        assert outcome_by_id[event['event_id']]['completion_time_ns'] >= event['ingress_time_ns']
    signatures = defaultdict(set)
    for event in events:
        signatures[(event['method'], event['route'], event['service'])].add(by_id[event['event_id']]['label'])
    for name, rows in [('requests.csv', events), ('outcomes.csv', outcomes), ('labels.csv', ledger)]:
        write_csv(output / name, rows)
    report = dict(status='passed', dataset_kind='researcher-generated controlled HTTP smoke collection',
        collected_at=datetime.now(timezone.utc).isoformat(), seed=seed, runs=runs,
        sessions=runs*2, requests=len(events), attack_attempts=sum(r['label'] for r in ledger),
        successful_policy_violations=sum(r['policy_violation'] for r in ledger),
        status_counts=dict(Counter(r['status'] for r in outcomes)),
        mixed_label_feature_signatures=sum(len(labels)>1 for labels in signatures.values()),
        limitation='Method, normalized route and service conceal ownership. Randomized action order provides no designed temporal attack signal. This collection validates plumbing and labels; it is unsuitable for claiming sequence detection performance.',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.glob('*.csv'))})
    (output / 'audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'data' / 'controlled' / datetime.now().strftime('smoke_%Y%m%d_%H%M%S'))
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--runs', type=int, default=6)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be positive')
    collect(args.output, args.seed, args.runs)
