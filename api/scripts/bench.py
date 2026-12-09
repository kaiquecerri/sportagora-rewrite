"""Mede o tempo de resposta da API (rode depois de scripts.seed_load).

    python -m scripts.bench [http://127.0.0.1:8000]

Para cada rota: 1ª chamada, mediana e p95 de 30 chamadas em série; depois uma rodada
concorrente (20 clientes) para ver vazão. O login usa argon2 (lento DE PROPÓSITO).
"""
import json
import statistics
import sys
import threading
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")


def call(path, method="GET", token=None, data=None, form=None):
    headers = {}
    body = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(data).encode()
    if form is not None:
        body = urllib.parse.urlencode(form).encode()
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = r.read()
            status = r.status
    except HTTPError as e:
        payload, status = e.read(), e.code
    return (time.perf_counter() - t) * 1000, status, payload


def login(n):
    _ms, st, body = call("/auth/token", "POST", form={"username": f"carga+{n}@carga.test", "password": "carga-teste-123"})
    assert st == 200, (st, body)
    return json.loads(body)["access_token"]


def measure(name, path, token=None, runs=30):
    first, st, body = call(path, token=token)
    times = [call(path, token=token)[0] for _ in range(runs)]
    times.sort()
    print(f"{name:<44} {st}  1ª {first:7.1f}  med {statistics.median(times):7.1f}  p95 {times[int(runs * 0.95) - 1]:7.1f} ms  {len(body) / 1024:6.1f} KB")


def main():
    org = login(1)          # organizador (≈100 eventos)
    common = login(5000)    # usuário comum
    print(f"API: {BASE}\n")
    ms, *_ = call("/auth/token", "POST", form={"username": "carga+7@carga.test", "password": "carga-teste-123"})
    print(f"{'POST /auth/token (argon2)':<44} 200  {ms:7.1f} ms\n")

    measure("GET /health", "/health")
    measure("GET /sports", "/sports")
    measure("GET /events (página 1)", "/events?limit=12")
    measure("GET /events (limit=50)", "/events?limit=50")
    measure("GET /events offset no teto (10.000)", "/events?limit=12&offset=10000")
    measure("GET /events?sport_id=3", "/events?limit=12&sport_id=3")
    measure("GET /events?uf=SP&city=Barueri", "/events?limit=12&uf=SP&city=Barueri")
    measure("GET /events?q=Corrida (busca por título)", "/events?limit=12&q=Corrida")
    measure("GET /events?q=zzzz (busca sem resultado)", "/events?limit=12&q=zzzz")
    measure("GET /events/{id}", "/events/1234")
    measure("GET /events/{id}/tickets", "/events/1234/tickets")
    measure("GET /users/me", "/users/me", common)
    measure("GET /users/me/events (organizador)", "/users/me/events", org)
    measure("GET /users/me/registrations", "/users/me/registrations", common)

    print("\nConcorrência: 20 clientes x 15 chamadas de GET /events?limit=12")
    errors, times = [], []
    lock = threading.Lock()

    def worker():
        for _ in range(15):
            ms, st, _ = call("/events?limit=12")
            with lock:
                times.append(ms)
                if st != 200:
                    errors.append(st)

    t0 = time.perf_counter()
    threads = [threading.Thread(target=worker) for _ in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    total = time.perf_counter() - t0
    times.sort()
    print(f"  {len(times)} chamadas em {total:.1f}s = {len(times) / total:.0f} req/s | med {statistics.median(times):.0f} ms | p95 {times[int(len(times) * .95)]:.0f} ms | erros {len(errors)}")


if __name__ == "__main__":
    main()
