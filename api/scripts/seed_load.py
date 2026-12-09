"""Popula o banco com dados de carga para testar desempenho.

    python -m scripts.seed_load            # insere ~100 mil linhas por tabela principal
    python -m scripts.seed_load --n=20000  # quantidade menor (usuários, eventos, endereços...)
    python -m scripts.seed_load --clean    # remove só o que este script criou

Tudo que é criado aqui fica identificável (e-mail `carga+N@carga.test`), então o --clean
não encosta nos dados reais. Todos os usuários de carga têm a senha `carga-teste-123`.
Usa generate_series do Postgres: 100 mil linhas entram em poucos segundos.
"""
import sys
import time

from sqlalchemy import create_engine, text

from app.core.config import settings
from app.core.security import hash_password

N = 100_000
for _arg in sys.argv[1:]:
    if _arg.startswith("--n="):
        N = int(_arg[4:])
ORGANIZERS = max(10, N // 100)  # 1% dos usuários organizam eventos (≈100 eventos cada)

CITIES = [
    ("SP", "São Paulo"), ("SP", "Barueri"), ("SP", "Osasco"), ("SP", "Carapicuíba"), ("SP", "Campinas"),
    ("SP", "Santos"), ("SP", "Jandira"), ("RJ", "Rio de Janeiro"), ("RJ", "Niterói"), ("MG", "Belo Horizonte"),
    ("MG", "Uberlândia"), ("PR", "Curitiba"), ("PR", "Londrina"), ("RS", "Porto Alegre"), ("SC", "Florianópolis"),
    ("BA", "Salvador"), ("PE", "Recife"), ("CE", "Fortaleza"), ("DF", "Brasília"), ("GO", "Goiânia"),
]

CLEAN = [
    # inscrições dos usuários de carga E inscrições de contas reais em eventos de carga
    (
        "DELETE FROM registrations WHERE user_id IN (SELECT id FROM users WHERE email LIKE 'carga+%@carga.test') "
        "OR ticket_id IN (SELECT t.id FROM tickets t JOIN events e ON e.id = t.event_id "
        "JOIN users u ON u.id = e.user_id WHERE u.email LIKE 'carga+%@carga.test')"
    ),
    "DELETE FROM tickets WHERE event_id IN (SELECT id FROM events WHERE user_id IN (SELECT id FROM users WHERE email LIKE 'carga+%@carga.test'))",
    "DELETE FROM events WHERE user_id IN (SELECT id FROM users WHERE email LIKE 'carga+%@carga.test')",
    "DELETE FROM address WHERE street LIKE 'Rua Carga %'",
    "DELETE FROM users WHERE email LIKE 'carga+%@carga.test'",
]


def main() -> None:
    engine = create_engine(settings.database_url)
    if "--clean" in sys.argv:
        with engine.begin() as conn:
            for stmt in CLEAN:
                print(f"{conn.execute(text(stmt)).rowcount:>8} linhas  <- {stmt[:60]}...")
        return

    pw = hash_password("carga-teste-123")
    t0 = time.perf_counter()
    cities_sql = ",".join(f"('{uf}','{city}')" for uf, city in CITIES)
    with engine.begin() as conn:
        conn.execute(text("SELECT 1 FROM users WHERE email = 'carga+1@carga.test'")).first() and sys.exit(
            "Já existem dados de carga. Rode com --clean antes."
        )
        c = {"n": N, "org": ORGANIZERS, "pw": pw}
        conn.execute(text("""
            INSERT INTO users (name, email, password_hash, birth_date, permission, status)
            SELECT 'Usuário Carga ' || g, 'carga+' || g || '@carga.test', :pw,
                   date '1970-01-01' + (random() * 12000)::int,
                   CASE WHEN g <= :org THEN 'organizador'::permission_types ELSE 'comum'::permission_types END,
                   'ativada'::account_status
            FROM generate_series(1, :n) g"""), c)
        print(f"usuários      {time.perf_counter() - t0:6.1f}s")

        conn.execute(text(f"""
            INSERT INTO address (cep, street, district, house_number, uf, city)
            SELECT lpad((random() * 99999999)::int::text, 8, '0'), 'Rua Carga ' || g, 'Bairro ' || (g % 200),
                   (g % 999 + 1)::text, v.uf, v.city
            FROM generate_series(1, :n) g
            JOIN (SELECT row_number() OVER () - 1 AS i, uf, city FROM (VALUES {cities_sql}) AS t(uf, city)) v
              ON v.i = g % {len(CITIES)}"""), c)
        print(f"endereços     {time.perf_counter() - t0:6.1f}s")

        conn.execute(text("""
            WITH org AS (SELECT id, row_number() OVER (ORDER BY id) AS rn FROM users
                         WHERE email LIKE 'carga+%@carga.test' AND permission = 'organizador'),
                 addr AS (SELECT id, row_number() OVER (ORDER BY id) AS rn FROM address WHERE street LIKE 'Rua Carga %'),
                 sp AS (SELECT array_agg(id ORDER BY id) AS ids FROM sports),
                 gen AS (SELECT g, CASE WHEN random() < 0.7 THEN now() + (random() * 365 + 1) * interval '1 day'
                                        ELSE now() - (random() * 365 + 2) * interval '1 day' END AS s
                         FROM generate_series(1, :n) g)
            INSERT INTO events (user_id, sport_id, address_id, title, description, starts_at, ends_at, active, banner)
            SELECT org.id, sp.ids[1 + (g % array_length(sp.ids, 1))], addr.id,
                   'Evento Carga ' || g || ' ' || (ARRAY['Torneio','Corrida','Racha','Campeonato','Treino'])[1 + g % 5],
                   '<p>Descrição do evento de carga ' || g || '. ' || repeat('Texto de enchimento para dar peso realista. ', 8) || '</p>',
                   s, s + interval '3 hours', (random() < 0.95), NULL  -- sem capa: o site mostra a capa padrão do esporte
            FROM gen JOIN org ON org.rn = 1 + (g % :org) JOIN addr ON addr.rn = g CROSS JOIN sp"""), c)
        print(f"eventos       {time.perf_counter() - t0:6.1f}s")

        conn.execute(text("""
            INSERT INTO tickets (event_id, name, value, quantity, sold)
            SELECT e.id, t.name, t.value, 200, 0
            FROM events e JOIN users u ON u.id = e.user_id AND u.email LIKE 'carga+%@carga.test'
            CROSS JOIN (VALUES ('Inteira', 40.00), ('Meia', 20.00)) AS t(name, value)"""))
        print(f"ingressos     {time.perf_counter() - t0:6.1f}s")

        conn.execute(text("""
            INSERT INTO registrations (user_id, ticket_id, paid_at, price_paid)
            SELECT u.id, t.id, now(), t.value
            FROM generate_series(1, :n) g
            JOIN (SELECT id, row_number() OVER (ORDER BY id) AS rn FROM users WHERE email LIKE 'carga+%@carga.test') u ON u.rn = g
            JOIN (SELECT id, value, row_number() OVER (ORDER BY id) AS rn FROM tickets
                  WHERE event_id IN (SELECT id FROM events WHERE title LIKE 'Evento Carga %')) t ON t.rn = g"""), c)
        conn.execute(text("""
            UPDATE tickets t SET sold = s.n FROM (SELECT ticket_id, count(*) n FROM registrations GROUP BY ticket_id) s
            WHERE s.ticket_id = t.id"""))
        print(f"inscrições    {time.perf_counter() - t0:6.1f}s")
        conn.execute(text("ANALYZE"))
    print(f"pronto em {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
