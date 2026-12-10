"""Enche o site com eventos de demonstração (passados e futuros) para apresentações.

    python -m scripts.seed_demo                    # cria (ou completa) os eventos de demonstração
    python -m scripts.seed_demo --with-paid-sales  # também registra vendas em ingressos pagos
    python -m scripts.seed_demo --reset            # apaga o que o script criou e cria de novo
    python -m scripts.seed_demo --clean            # apaga tudo que o script criou

Em produção (Docker):  docker compose exec api python -m scripts.seed_demo

Tudo que é criado aqui é identificável: os usuários usam e-mails `@sportagora.demo` e toda
descrição de evento começa com um aviso de que é um evento de teste, sem vínculo com a
organização real citada. As fotos de capa vêm do Wikimedia Commons (licenças livres); os
autores e licenças estão em `scripts/demo_photos/CREDITS.md`.

Por segurança, as contas de demonstração NÃO têm senha utilizável (ninguém consegue entrar
nelas). Por padrão, os ingressos pagos também recebem inscrições, mas com valor pago R$ 0,00
(como se fossem cortesias): o site parece movimentado e a tela de repasses do administrador
não ganha valores falsos. Com --with-paid-sales as inscrições registram o preço cheio
(use só em ambiente de apresentação).
"""
import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import delete, select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    AccountStatus,
    Address,
    Event,
    Favorite,
    PermissionType,
    Registration,
    Review,
    Sport,
    Ticket,
    User,
)
from app.services import images
from app.services.images import Kind

DOMAIN = "@sportagora.demo"
PHOTOS = Path(__file__).parent / "demo_photos"
FREE_ONLY = "--with-paid-sales" not in sys.argv

DISCLAIMER = (
    "<p><strong>⚠️ Evento de demonstração.</strong> Este evento existe apenas para testes e "
    "apresentação do Sport Agora. Ele <strong>não é oficial</strong>: não tem qualquer vínculo com a "
    "empresa ou a organização que realiza o evento real citado, e nenhuma inscrição aqui é válida "
    "na vida real.</p>"
)

ORGANIZERS = [
    "Demo · Equipe de Corridas",
    "Demo · Liga Amadora",
    "Demo · Coletivo Skate e Bike",
    "Demo · Clube Raquete e Areia",
]
PEOPLE = [
    "Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Alves", "Elisa Rocha", "Fábio Nunes", "Gabriela Dias",
    "Hugo Prado", "Isabela Costa", "João Pereira", "Karina Teixeira", "Lucas Barros", "Marina Freitas",
    "Nicolas Ramos", "Olívia Santos", "Paulo Garcia", "Quésia Ribeiro", "Rafael Moura", "Sofia Carvalho",
    "Thiago Martins", "Ursula Nogueira", "Vítor Cardoso", "Wanda Pires", "Xavier Duarte", "Yasmin Lopes",
    "Zeca Andrade", "Amanda Reis", "Beto Fonseca", "Camila Azevedo", "Davi Ferraz", "Eduarda Melo",
    "Felipe Castro", "Giovana Batista", "Henrique Vaz", "Iara Monteiro", "Jonas Cunha", "Larissa Pinto",
    "Murilo Campos", "Natália Borges", "Otávio Leal",
]
COMMENTS = [
    "Organização ótima, tudo no horário.", "Muito bom! Voltaria com certeza.", "Ambiente animado e bem cuidado.",
    "Gostei bastante do local e da estrutura.", "Poderia ter mais pontos de água, mas valeu muito a pena.",
    "Excelente experiência, recomendo.", "Fila de entrada um pouco longa, de resto perfeito.",
    "Melhor evento do ano para mim!", "Bem organizado e com gente simpática.", None, None,
]


def next_date(month: int, day: int) -> date:
    today = date.today()
    d = date(today.year, month, day)
    return d if d >= today else date(today.year + 1, month, day)


def prev_date(month: int, day: int) -> date:
    today = date.today()
    d = date(today.year, month, day)
    return d if d < today else date(today.year - 1, month, day)


def offset(days: int) -> date:
    return date.today() + timedelta(days=days)


# (foto, título, esporte, cidade, UF, rua, bairro, número, data, hora, duração em h, ingressos, ocupação, texto)
# ingressos: lista de (nome, preço, quantidade)
Y = date.today().year
EVENTS = [
    # ---------- que ainda vão acontecer ----------
    ("sao-silvestre", f"Corrida de São Silvestre {Y}", "Corrida", "São Paulo", "SP", "Av. Paulista", "Bela Vista", "1578",
     next_date(12, 31), 8, 4, [("Percurso 15 km", 230, 40)], 0.55,
     "A tradicional prova de fim de ano pelas ruas de São Paulo, com largada na Avenida Paulista."),
    ("maratona-rio", "Maratona do Rio de Janeiro", "Corrida", "Rio de Janeiro", "RJ", "Av. Infante Dom Henrique", "Flamengo", "s/n",
     offset(170), 6, 6, [("Maratona 42 km", 320, 40), ("Meia maratona 21 km", 210, 40)], 0.35,
     "Percurso à beira-mar passando por Aterro do Flamengo, Leme e Barra."),
    ("rio-open", "Rio Open: quartas de final (arquibancada)", "Tênis", "Rio de Janeiro", "RJ", "R. Jardim Botânico", "Lagoa", "1003",
     offset(75), 13, 8, [("Arquibancada geral", 180, 40)], 0.5,
     "Acompanhe as quartas de final do torneio de tênis em quadras de saibro."),
    ("volei-praia", "Circuito Brasileiro de Vôlei de Praia: etapa Santos", "Vôlei", "Santos", "SP", "Av. Pres. Wilson", "Gonzaga", "s/n",
     offset(40), 9, 8, [("Entrada solidária (1 kg de alimento)", 0, 40)], 0.45,
     "Etapa do circuito com as melhores duplas do país, na areia da praia."),
    ("natacao", "Travessia de águas abertas: Praia Grande", "Natação", "Praia Grande", "SP", "Av. Pres. Kennedy", "Boqueirão", "s/n",
     offset(55), 7, 4, [("Travessia 1,5 km", 90, 40), ("Travessia 3 km", 120, 30)], 0.3,
     "Prova de natação em águas abertas, com apoio de caiaques e equipe de resgate."),
    ("skate-street", "Street Skate Jam: Praça Roosevelt", "Skate", "São Paulo", "SP", "Praça Franklin Roosevelt", "Consolação", "s/n",
     offset(12), 14, 5, [("Participante", 0, 40)], 0.6,
     "Encontro aberto de skatistas com pistas de street, sorteios e mesa de som."),
    ("ciclismo", "Pedal da Cidade: passeio ciclístico", "Ciclismo", "São Paulo", "SP", "Av. Paulista", "Bela Vista", "1000",
     offset(9), 8, 3, [("Participação livre", 0, 40)], 0.7,
     "Passeio de bicicleta de 20 km para todos os níveis, com paradas de hidratação."),
    ("futebol-varzea", "Pelada de fim de ano: Parque Villa-Lobos", "Futebol", "São Paulo", "SP", "Av. Prof. Fonseca Rodrigues", "Alto de Pinheiros", "2001",
     offset(16), 9, 3, [("Jogador de linha", 15, 18), ("Goleiro", 0, 4)], 0.6,
     "Pelada amistosa aberta, com times sorteados na hora e confraternização no final."),
    ("futsal", "Copa Barueri de Futsal", "Futsal", "Barueri", "SP", "Av. Henriqueta Mendes Guerra", "Centro", "100",
     offset(24), 10, 8, [("Inscrição individual", 30, 40)], 0.5,
     "Torneio de futsal com fase de grupos e finais no mesmo dia."),
    ("basquete-3x3", "Basquete 3x3 no Ibirapuera", "Basquete", "São Paulo", "SP", "Av. Pedro Álvares Cabral", "Vila Mariana", "s/n",
     offset(6), 15, 4, [("Jogador", 0, 24)], 0.95,
     "Torneio de rua 3x3, meia quadra, jogos de 10 minutos."),
    ("handebol", "Torneio de Handebol Misto", "Handebol", "Osasco", "SP", "Av. dos Autonomistas", "Vila Yara", "1400",
     offset(30), 9, 7, [("Inscrição individual", 20, 40)], 0.4,
     "Times mistos formados na hora, para quem quer começar ou voltar ao handebol."),
    ("maratona-sp", "Meia Maratona de São Paulo", "Corrida", "São Paulo", "SP", "Av. Pedro Álvares Cabral", "Ibirapuera", "s/n",
     offset(95), 6, 4, [("Meia maratona 21 km", 150, 40), ("Corrida 10 km", 110, 40)], 0.25,
     "Largada no Ibirapuera, com percurso plano e ótimo para quem busca recorde pessoal."),
    ("ibirapuera-corrida", "Aulão de corrida no Ibirapuera", "Corrida", "São Paulo", "SP", "Av. Pedro Álvares Cabral", "Vila Mariana", "s/n",
     offset(3), 7, 2, [("Aula gratuita", 0, 30)], 0.6,
     "Treino coletivo para iniciantes, com aquecimento, técnica e alongamento."),
    ("tenis-saibro", "Torneio de Tênis Amador: saibro", "Tênis", "Campinas", "SP", "Av. Dr. Heitor Penteado", "Taquaral", "1500",
     offset(21), 8, 8, [("Inscrição simples", 60, 32)], 0.5,
     "Chaves por nível, jogos de simples em quadra de saibro."),
    ("futebol-society", "Futebol society: quarta do bem", "Futebol", "Carapicuíba", "SP", "Av. Rui Barbosa", "Centro", "300",
     offset(2), 20, 2, [("Jogador", 0, 14)], 1.0,
     "Pelada semanal de society, vagas limitadas (lista de espera pelo site)."),
    ("corrida-rua", "Corrida de rua 5K: Beira-mar de Santos", "Corrida", "Santos", "SP", "Av. Pres. Wilson", "Gonzaga", "s/n",
     offset(45), 7, 3, [("Corrida 5 km", 80, 40)], 0.3,
     "Percurso plano de 5 km pelos jardins da praia, com kit e medalha de participação."),
    # ---------- que já aconteceram ----------
    ("sao-silvestre", f"Corrida de São Silvestre {Y - 1}", "Corrida", "São Paulo", "SP", "Av. Paulista", "Bela Vista", "1578",
     prev_date(12, 31), 8, 4, [("Percurso 15 km", 210, 40)], 1.0,
     "Edição do ano passado da tradicional prova de fim de ano."),
    ("maratona-sp", "Maratona de São Paulo", "Corrida", "São Paulo", "SP", "Av. Pedro Álvares Cabral", "Ibirapuera", "s/n",
     offset(-240), 6, 6, [("Maratona 42 km", 280, 40)], 0.9,
     "Maratona de rua com largada e chegada no Ibirapuera."),
    ("rio-open", "Rio Open: rodada de abertura", "Tênis", "Rio de Janeiro", "RJ", "R. Jardim Botânico", "Lagoa", "1003",
     offset(-290), 12, 8, [("Arquibancada geral", 150, 40)], 0.95,
     "Primeiros jogos do torneio de tênis em saibro."),
    ("volei-praia", "Circuito de Vôlei de Praia: etapa Rio", "Vôlei", "Rio de Janeiro", "RJ", "Av. Atlântica", "Copacabana", "s/n",
     offset(-120), 9, 8, [("Entrada solidária", 0, 40)], 1.0,
     "Etapa do circuito na areia de Copacabana."),
    ("natacao", "Travessia a nado: Santos", "Natação", "Santos", "SP", "Av. Bartolomeu de Gusmão", "Ponta da Praia", "s/n",
     offset(-75), 7, 4, [("Travessia 2 km", 100, 40)], 0.8,
     "Travessia em águas abertas com apoio de caiaques."),
    ("skate-street", "Skate Jam Praça Roosevelt: edição de inverno", "Skate", "São Paulo", "SP", "Praça Franklin Roosevelt", "Consolação", "s/n",
     offset(-50), 14, 5, [("Participante", 0, 40)], 0.9,
     "Encontro de skatistas com várias baterias de street."),
    ("ciclismo", "Pedal de aniversário de São Paulo", "Ciclismo", "São Paulo", "SP", "Av. Paulista", "Bela Vista", "1000",
     prev_date(1, 25), 8, 3, [("Participação livre", 0, 40)], 1.0,
     "Passeio ciclístico comemorativo pelas principais avenidas."),
    ("futebol-varzea", "Pelada beneficente: Villa-Lobos", "Futebol", "São Paulo", "SP", "Av. Prof. Fonseca Rodrigues", "Alto de Pinheiros", "2001",
     offset(-30), 9, 3, [("Jogador de linha", 0, 22)], 1.0,
     "Pelada com arrecadação de agasalhos."),
    ("futsal", "Torneio de futsal de Osasco", "Futsal", "Osasco", "SP", "Av. dos Autonomistas", "Vila Yara", "1400",
     offset(-60), 10, 8, [("Inscrição individual", 0, 40)], 0.9,
     "Torneio de um dia com finais à tarde."),
    ("basquete-3x3", "Basquete 3x3: torneio de rua", "Basquete", "São Paulo", "SP", "Av. Pedro Álvares Cabral", "Vila Mariana", "s/n",
     offset(-18), 15, 4, [("Jogador", 0, 24)], 1.0,
     "Edição passada do torneio de rua."),
    ("corrida-rua", "Corrida 5K de Barueri", "Corrida", "Barueri", "SP", "Alameda Rio Negro", "Alphaville", "500",
     offset(-9), 7, 3, [("Corrida 5 km", 0, 40)], 0.85,
     "Corrida de rua em Alphaville, com percurso fechado ao trânsito."),
    ("tenis-saibro", "Aulão de tênis para iniciantes", "Tênis", "Campinas", "SP", "Av. Dr. Heitor Penteado", "Taquaral", "1500",
     offset(-100), 9, 3, [("Aula gratuita", 0, 20)], 0.9,
     "Aula coletiva de fundamentos com professores voluntários."),
]


def _user(db, email: str, name: str, organizer: bool = False) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            name=name, email=email,
            password_hash=hash_password(random.SystemRandom().randbytes(24).hex()),  # ninguém sabe: não dá para entrar
            permission=PermissionType.ORGANIZADOR if organizer else PermissionType.COMUM,
            status=AccountStatus.ATIVADA, email_verified_at=datetime.now(UTC),
            plan="pro" if organizer else "gratis",
            plan_expires_at=datetime.now(UTC) + timedelta(days=3650) if organizer else None,
        )
        db.add(user)
        db.flush()
    return user


def _demo_users(db) -> list[User]:
    return list(db.scalars(select(User).where(User.email.like(f"%{DOMAIN}"))))


def clean(db) -> None:
    users = _demo_users(db)
    ids = [u.id for u in users]
    events = list(db.scalars(select(Event).where(Event.user_id.in_(ids)))) if ids else []
    eids = [e.id for e in events]
    banners = [e.banner for e in events if e.banner]
    if eids:
        tickets = select(Ticket.id).where(Ticket.event_id.in_(eids))
        db.execute(delete(Registration).where(Registration.ticket_id.in_(tickets)))
        db.execute(delete(Review).where(Review.event_id.in_(eids)))
        db.execute(delete(Favorite).where(Favorite.event_id.in_(eids)))
        addresses = [e.address_id for e in events]
        db.execute(delete(Ticket).where(Ticket.event_id.in_(eids)))
        db.execute(delete(Event).where(Event.id.in_(eids)))
        db.execute(delete(Address).where(Address.id.in_(addresses)))
    if ids:
        db.execute(delete(Favorite).where(Favorite.user_id.in_(ids)))
        db.execute(delete(Review).where(Review.user_id.in_(ids)))
        db.execute(delete(User).where(User.id.in_(ids)))
    db.flush()
    for path in banners:
        images.delete(path)
    print(f"removidos: {len(eids)} eventos e {len(ids)} contas de demonstração")


def seed(db) -> None:
    rng = random.Random(42)  # resultado repetível
    orgs = [_user(db, f"demo.org{i + 1}{DOMAIN}", name, organizer=True) for i, name in enumerate(ORGANIZERS)]
    people = [_user(db, f"demo.user{i + 1}{DOMAIN}", name) for i, name in enumerate(PEOPLE)]
    sports = {s.name: s.id for s in db.scalars(select(Sport))}
    now = datetime.now(UTC)
    made = skipped = 0
    for n, (photo, title, sport, city, uf, street, district, number, day, hour, hours, tickets, fill, blurb) in enumerate(EVENTS):
        if sport not in sports:
            print(f"! esporte '{sport}' não existe: '{title}' ignorado")
            continue
        owner = orgs[n % len(orgs)]
        if db.scalar(select(Event.id).where(Event.user_id == owner.id, Event.title == title)):
            skipped += 1
            continue
        start = datetime.combine(day, time(hour, 0), tzinfo=UTC) + timedelta(hours=3)  # horário de Brasília
        banner = None
        file = PHOTOS / f"{photo}.jpg"
        if file.exists():
            banner = images.save(file.read_bytes(), Kind.EVENT_BANNER)
        else:
            print(f"! sem foto '{photo}.jpg' para '{title}'")
        event = Event(
            user_id=owner.id, sport_id=sports[sport], title=title[:100], banner=banner,
            address=Address(uf=uf, city=city, street=street, district=district, house_number=number[:6]),
            description=f"{DISCLAIMER}<p>{blurb}</p>",
            starts_at=start, ends_at=start + timedelta(hours=hours),
            created_at=min(now, start - timedelta(days=rng.randint(10, 40))),
        )
        db.add(event)
        db.flush()
        past = event.ends_at < now
        crowd = people[:]
        rng.shuffle(crowd)
        attendees: list[User] = []
        for name, price, quantity in tickets:
            ticket = Ticket(event_id=event.id, name=name[:30], value=price, quantity=quantity, sold=0)
            db.add(ticket)
            db.flush()
            wanted = round(quantity * fill)
            take = [crowd.pop() for _ in range(min(wanted, len(crowd)))]
            for user in take:
                bought = min(now, event.created_at + timedelta(days=rng.randint(1, 20)))
                db.add(Registration(
                    user_id=user.id, ticket_id=ticket.id, created_at=bought, paid_at=bought, price_paid=0 if FREE_ONLY else price,
                    used_at=event.starts_at + timedelta(minutes=rng.randint(-20, 30)) if past and rng.random() < 0.88 else None,
                ))
            ticket.sold = len(take)
            attendees += take
        if past:
            for user in attendees:
                if rng.random() < 0.45:
                    db.add(Review(
                        event_id=event.id, user_id=user.id, rating=rng.choices([3, 4, 5], [1, 3, 5])[0],
                        comment=rng.choice(COMMENTS), created_at=event.ends_at + timedelta(hours=rng.randint(2, 70)),
                    ))
        else:
            for user in rng.sample(people, k=rng.randint(0, 6)):
                db.add(Favorite(user_id=user.id, event_id=event.id))
        made += 1
    db.commit()
    print(f"demonstração: {made} eventos criados, {skipped} já existiam "
          f"({'ingressos pagos com inscrições a R$ 0,00 (cortesia)' if FREE_ONLY else 'com vendas pagas a preço cheio'})")


with SessionLocal() as session:
    if "--clean" in sys.argv or "--reset" in sys.argv:
        clean(session)
        session.commit()
    if "--clean" not in sys.argv:
        seed(session)
