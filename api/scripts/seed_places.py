"""Popula o Pratique (mapa) com locais reais de prática esportiva.

Duas etapas, para que o servidor não precise de internet nem de geocodificação:

    1) python -m scripts.seed_places --geocode   # busca as coordenadas no OpenStreetMap (Nominatim)
                                                 # e grava scripts/places_geocoded.json (revise antes de usar)
    2) python -m scripts.seed_places             # carrega o JSON no banco (locais já aprovados)
       python -m scripts.seed_places --clean     # remove só os locais criados por este script

Terceira etapa opcional, em massa:

    python -m scripts.seed_places --osm          # baixa centenas de locais com nome do OpenStreetMap
                                                 # (API Overpass) de ~130 cidades e grava places_osm.json
    python -m scripts.seed_places --osm=SP       # só as cidades de um estado (retoma de onde parou)

O carregamento (sem opção) usa os dois arquivos: places_geocoded.json (lista curada) e places_osm.json.

Os nomes e endereços abaixo foram conferidos em fontes públicas (prefeituras, guias, OSM). As
COORDENADAS nunca são digitadas à mão: vêm do OpenStreetMap, e o resultado só é aceito se cair no
estado (UF) esperado. O que o Nominatim não achar é listado e ignorado.

Quem for ao local deve confirmar horários e disponibilidade: eles mudam e não são guardados aqui.
Dados de mapa: © colaboradores do OpenStreetMap (ODbL).
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

DATA_FILE = Path(__file__).with_name("places_geocoded.json")
OSM_FILE = Path(__file__).with_name("places_osm.json")
OVERPASS = "https://overpass-api.de/api/interpreter"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "sportagora-places-seed/1.0 (projeto de portfolio)"
NOTE = "Confira horários e disponibilidade antes de ir."

STATE_UF = {
    "São Paulo": "SP", "Rio de Janeiro": "RJ", "Minas Gerais": "MG", "Paraná": "PR", "Rio Grande do Sul": "RS",
    "Santa Catarina": "SC", "Distrito Federal": "DF", "Pernambuco": "PE", "Ceará": "CE", "Bahia": "BA",
    "Goiás": "GO", "Pará": "PA", "Amazonas": "AM", "Espírito Santo": "ES",
}

F, FS, V, B, H, T, N, C, CI, SK = (
    "Futebol", "Futsal", "Vôlei", "Basquete", "Handebol", "Tênis", "Natação", "Corrida", "Ciclismo", "Skate",
)

# (nome, cidade, UF, busca no Nominatim, esportes, descrição, endereço de exibição (opcional))
PLACES = [
    # ---- Grande São Paulo ----
    ("Parque Villa-Lobos", "São Paulo", "SP", "Parque Villa-Lobos, São Paulo", [F, FS, B, C, CI],
     "Parque estadual com pista de cooper, ciclovia, quadras e campos.", "Av. Prof. Fonseca Rodrigues, 2001 - Alto de Pinheiros"),
    ("Vans Skatepark São Paulo (Parque Cândido Portinari)", "São Paulo", "SP", "Parque Cândido Portinari, São Paulo", [SK],
     "Pista de skate pública anexa ao Parque Villa-Lobos.", None),
    ("Parque Ibirapuera", "São Paulo", "SP", "Parque Ibirapuera, São Paulo", [C, CI, F],
     "Maior parque urbano da capital: pistas de corrida e ciclovia.", "Av. Pedro Álvares Cabral - Vila Mariana"),
    ("Ginásio do Ibirapuera (Geraldo José de Almeida)", "São Paulo", "SP", "Ginásio do Ibirapuera, São Paulo", [B, V, H, FS],
     "Ginásio poliesportivo municipal usado por campeonatos de quadra.", "R. Manoel da Nóbrega, 1361 - Paraíso"),
    ("Centro Esportivo Tietê", "São Paulo", "SP", "Centro Esportivo Tietê, Avenida Santos Dumont, São Paulo", [T, FS, B, V, C],
     "Centro esportivo municipal com quadras de tênis, ginásio e pista de atletismo.", "Av. Santos Dumont, 843 - Luz"),
    ("CERET - Centro de Esportes do Trabalhador", "São Paulo", "SP", "CERET Tatuapé, São Paulo", [N, FS, V, C],
     "Centro esportivo municipal no Tatuapé, conhecido pela grande piscina.", None),
    ("Parque do Carmo", "São Paulo", "SP", "Parque do Carmo, São Paulo", [C, CI, F],
     "Parque municipal na zona leste com pistas de caminhada e corrida.", None),
    ("Praça Franklin Roosevelt", "São Paulo", "SP", "Praça Franklin Roosevelt, São Paulo", [SK],
     "Praça central tradicional entre skatistas da cidade.", None),
    ("Parque Municipal Dom José", "Barueri", "SP", "Parque Municipal Dom José, Barueri", [SK, FS, B, T, V],
     "Parque com pista de skate e quadras poliesportivas.", "R. Ângela Mirella, 500 - Barueri"),
    ("Arena Barueri", "Barueri", "SP", "Arena Barueri, Barueri", [F],
     "Estádio municipal de Barueri.", None),
    ("Parque Imperial (Taddeo Cananéia)", "Barueri", "SP", "Parque Taddeo Cananéia, Barueri", [SK, FS, B],
     "Parque municipal com pista de skate e equipamentos esportivos.", None),
    ("Lagoa do Taquaral (Parque Portugal)", "Campinas", "SP", "Lagoa do Taquaral, Campinas", [C, CI],
     "Parque em torno da lagoa, com pista de caminhada e ciclovia.", None),
    ("Orla da Praia de Santos", "Santos", "SP", "Praia do Gonzaga, Santos", [CI, C, V],
     "Longa faixa de jardins e ciclovia à beira-mar, com quadras de areia.", None),
    # ---- Rio de Janeiro ----
    ("Parque Madureira", "Rio de Janeiro", "RJ", "Parque Madureira, Rio de Janeiro", [SK, B, V, F, CI],
     "Parque com pista de skate, quadras e ciclovia.", "R. Soares Caldeira, 115 - Madureira"),
    ("Aterro do Flamengo", "Rio de Janeiro", "RJ", "Parque do Flamengo, Rio de Janeiro", [C, CI, SK, F],
     "Grande parque à beira da Baía de Guanabara, com ciclovia, pistas e campos.", None),
    ("Lagoa Rodrigo de Freitas", "Rio de Janeiro", "RJ", "Lagoa Rodrigo de Freitas, Rio de Janeiro", [C, CI],
     "Pista de corrida e ciclovia em volta da lagoa.", None),
    ("Parque Olímpico da Barra", "Rio de Janeiro", "RJ", "Parque Olímpico da Barra, Rio de Janeiro", [T, B, H, N],
     "Complexo olímpico com arenas de tênis, basquete, handebol e natação.", None),
    ("Parque Aquático Júlio Delamare", "Rio de Janeiro", "RJ", "Parque Aquático Júlio Delamare, Rio de Janeiro", [N],
     "Parque aquático no complexo do Maracanã.", "R. Prof. Eurico Rabelo, s/n - Maracanã"),
    ("Ginásio do Maracanãzinho", "Rio de Janeiro", "RJ", "Maracanãzinho, Rio de Janeiro", [V, B, H],
     "Ginásio tradicional do vôlei e do basquete brasileiros.", "R. Prof. Eurico Rabelo, s/n - Maracanã"),
    ("Praia de Ipanema", "Rio de Janeiro", "RJ", "Praia de Ipanema, Rio de Janeiro", [V, F, C],
     "Praia com redes de vôlei e futevôlei e calçadão para corrida.", None),
    # ---- Minas Gerais ----
    ("Ginásio do Mineirinho", "Belo Horizonte", "MG", "Mineirinho, Belo Horizonte", [V, B, H, FS],
     "Ginásio poliesportivo na Pampulha.", None),
    ("Orla da Lagoa da Pampulha", "Belo Horizonte", "MG", "Lagoa da Pampulha, Belo Horizonte", [C, CI],
     "Circuito em volta da lagoa para corrida e ciclismo.", None),
    # ---- Sul ----
    ("Parque Barigui", "Curitiba", "PR", "Parque Barigui, Curitiba", [C, CI, F],
     "Um dos maiores parques da cidade, com pistas e campos.", None),
    ("Parque São Lourenço", "Curitiba", "PR", "Parque São Lourenço, Curitiba", [C, CI],
     "Parque com pista de caminhada e corrida ao redor do lago.", None),
    ("Parque Farroupilha (Redenção)", "Porto Alegre", "RS", "Parque Farroupilha, Porto Alegre", [C, CI, F],
     "Parque central de Porto Alegre, frequentado por corredores e ciclistas.", None),
    ("Parque Marinha do Brasil", "Porto Alegre", "RS", "Parque Marinha do Brasil, Porto Alegre", [C, CI, F],
     "Parque à beira do Guaíba com pistas de corrida e ciclovia.", None),
    ("Beira-Mar Norte", "Florianópolis", "SC", "Avenida Beira-Mar Norte, Florianópolis", [C, CI],
     "Avenida à beira-mar com ciclovia e calçadão de corrida.", None),
    # ---- Centro-Oeste ----
    ("Parque da Cidade Dona Sarah Kubitschek", "Brasília", "DF", "Parque da Cidade Dona Sarah Kubitschek, Brasília", [C, CI, F, SK],
     "Um dos maiores parques urbanos do mundo, com pistas e quadras.", None),
    ("Ginásio Nilson Nelson", "Brasília", "DF", "Ginásio Nilson Nelson, Brasília", [V, B, H, FS],
     "Ginásio poliesportivo na capital.", "Setor de Recreação Pública Norte (SRPN) - Brasília"),
    ("Parque Flamboyant", "Goiânia", "GO", "Parque Flamboyant, Goiânia", [C, CI],
     "Parque urbano com pista de caminhada e corrida.", None),
    # ---- Nordeste ----
    ("Parque da Jaqueira", "Recife", "PE", "Parque da Jaqueira, Recife", [C, F],
     "Parque na zona norte do Recife, popular para corrida.", None),
    ("Orla de Boa Viagem", "Recife", "PE", "Praia de Boa Viagem, Recife", [C, CI, V],
     "Calçadão e ciclovia à beira-mar, com quadras de areia.", None),
    ("Parque do Cocó", "Fortaleza", "CE", "Parque do Cocó, Fortaleza", [C, CI],
     "Grande parque urbano com trilhas e pistas.", None),
    ("Avenida Beira-Mar", "Fortaleza", "CE", "Avenida Beira-Mar, Fortaleza", [C, CI, V],
     "Calçadão e ciclovia à beira da praia.", None),
    ("Parque de Pituaçu", "Salvador", "BA", "Parque de Pituaçu, Salvador", [C, CI],
     "Parque com ciclovia e pista de corrida em volta da lagoa.", None),
]


# Cidades consultadas no modo --osm: (nome no OSM, UF, máximo de locais guardados)
CITIES = (
    # Grande São Paulo e interior/litoral de SP
    [(c, "SP", 150 if c == "São Paulo" else 40) for c in [
        "São Paulo", "Guarulhos", "Osasco", "Barueri", "Carapicuíba", "Jandira", "Itapevi", "Cotia",
        "Santana de Parnaíba", "Taboão da Serra", "Embu das Artes", "Embu-Guaçu", "Itapecerica da Serra",
        "Santo André", "São Bernardo do Campo", "São Caetano do Sul", "Diadema", "Mauá", "Ribeirão Pires",
        "Mogi das Cruzes", "Suzano", "Poá", "Ferraz de Vasconcelos", "Arujá", "Francisco Morato",
        "Franco da Rocha", "Caieiras", "Mairiporã", "Campinas", "Jundiaí", "Sorocaba", "Santos",
        "São Vicente", "Guarujá", "Praia Grande", "Cubatão", "São José dos Campos", "Taubaté", "Jacareí",
        "Piracicaba", "Limeira", "Americana", "Indaiatuba", "Valinhos", "Vinhedo", "Louveira",
        "Ribeirão Preto", "Bauru", "Franca", "São José do Rio Preto", "Araraquara", "São Carlos",
        "Marília", "Presidente Prudente", "Araçatuba", "Botucatu", "Atibaia", "Bragança Paulista",
        "Itu", "Salto", "Mogi Guaçu", "Ubatuba", "Caraguatatuba", "São Sebastião", "Bertioga",
    ]]
    # Rio de Janeiro e Espírito Santo
    + [(c, "RJ", 120 if c == "Rio de Janeiro" else 30) for c in [
        "Rio de Janeiro", "Niterói", "São Gonçalo", "Duque de Caxias", "Nova Iguaçu", "Petrópolis",
        "Volta Redonda", "Campos dos Goytacazes", "Cabo Frio", "Angra dos Reis", "Macaé",
    ]]
    + [(c, "ES", 40) for c in ["Vitória", "Vila Velha", "Serra", "Cariacica"]]
    # Minas Gerais
    + [(c, "MG", 60 if c == "Belo Horizonte" else 30) for c in [
        "Belo Horizonte", "Contagem", "Betim", "Uberlândia", "Juiz de Fora", "Montes Claros",
        "Uberaba", "Ouro Preto", "Poços de Caldas", "Divinópolis",
    ]]
    # Sul
    + [(c, "PR", 60 if c == "Curitiba" else 30) for c in [
        "Curitiba", "Londrina", "Maringá", "Ponta Grossa", "Cascavel", "Foz do Iguaçu", "São José dos Pinhais",
    ]]
    + [(c, "SC", 40) for c in ["Florianópolis", "Joinville", "Blumenau", "Balneário Camboriú", "Chapecó", "Itajaí"]]
    + [(c, "RS", 60 if c == "Porto Alegre" else 30) for c in [
        "Porto Alegre", "Caxias do Sul", "Pelotas", "Canoas", "Santa Maria", "Gramado", "Novo Hamburgo",
    ]]
    # Centro-Oeste
    + [("Brasília", "DF", 80)]
    + [(c, "GO", 40) for c in ["Goiânia", "Aparecida de Goiânia", "Anápolis"]]
    + [(c, "MT", 30) for c in ["Cuiabá", "Várzea Grande"]]
    + [("Campo Grande", "MS", 40)]
    # Nordeste
    + [(c, "BA", 50 if c == "Salvador" else 30) for c in ["Salvador", "Feira de Santana", "Vitória da Conquista", "Porto Seguro"]]
    + [(c, "PE", 50 if c == "Recife" else 30) for c in ["Recife", "Olinda", "Jaboatão dos Guararapes", "Caruaru", "Petrolina"]]
    + [(c, "CE", 50 if c == "Fortaleza" else 30) for c in ["Fortaleza", "Juazeiro do Norte", "Sobral", "Caucaia"]]
    + [("Natal", "RN", 40), ("João Pessoa", "PB", 40), ("Campina Grande", "PB", 30), ("Maceió", "AL", 40),
       ("Aracaju", "SE", 40), ("São Luís", "MA", 40), ("Teresina", "PI", 40)]
    # Norte
    + [("Belém", "PA", 40), ("Manaus", "AM", 40), ("Porto Velho", "RO", 25), ("Rio Branco", "AC", 25),
       ("Macapá", "AP", 25), ("Boa Vista", "RR", 25), ("Palmas", "TO", 30)]
)

# Esporte do OSM (tag sport) -> esporte da plataforma
OSM_SPORTS = {
    "soccer": F, "football": F, "futsal": FS, "indoor_soccer": FS, "volleyball": V, "beachvolleyball": V,
    "beach_volleyball": V, "basketball": B, "handball": H, "tennis": T, "swimming": N, "running": C,
    "athletics": C, "cycling": CI, "bmx": CI, "skateboard": SK, "skating": SK,
}
KIND = {"sports_centre": "Centro esportivo", "stadium": "Estádio", "swimming_pool": "Piscina",
        "pitch": "Quadra ou campo", "track": "Pista", "skate_park": "Pista de skate"}
PRIORITY = {"sports_centre": 5, "stadium": 4, "swimming_pool": 4, "skate_park": 4, "track": 3, "pitch": 2}
PRIVATE_WORDS = ("condomínio", "condominio", "residencial", "edifício", "edificio", "particular")


# Caixa aproximada de cada estado (lat mín, lat máx, lng mín, lng máx). O Overpass não restringe a
# cidade ao estado, então "Salto", "Belém" etc. traziam homônimos de Portugal e de outros estados.
UF_BBOX = {
    "SP": (-25.4, -19.7, -53.2, -44.1), "RJ": (-23.4, -20.7, -44.9, -40.9), "ES": (-21.4, -17.8, -41.9, -39.6),
    "MG": (-22.95, -14.2, -51.1, -39.8), "PR": (-26.8, -22.5, -54.7, -48.0), "SC": (-29.4, -25.9, -53.9, -48.3),
    "RS": (-33.8, -27.0, -57.7, -49.6), "DF": (-16.1, -15.45, -48.3, -47.3), "GO": (-19.6, -12.3, -53.3, -45.9),
    "MT": (-18.1, -7.3, -61.7, -50.1), "MS": (-24.1, -17.1, -58.2, -50.9), "BA": (-18.4, -8.5, -46.7, -37.3),
    "PE": (-9.6, -7.2, -41.4, -34.7), "CE": (-7.9, -2.7, -41.5, -37.2), "RN": (-6.9, -4.8, -38.7, -34.9),
    "PB": (-8.4, -6.0, -38.9, -34.7), "AL": (-10.6, -8.7, -38.3, -35.1), "SE": (-11.6, -9.4, -38.3, -36.3),
    "MA": (-10.4, -1.0, -48.8, -41.7), "PI": (-10.99, -2.7, -45.99, -40.3), "PA": (-9.9, 2.7, -58.9, -46.0),
    "AM": (-9.9, 2.3, -73.9, -56.0), "RO": (-13.8, -7.9, -66.9, -59.7), "AC": (-11.2, -7.0, -74.0, -66.5),
    "AP": (-1.3, 4.5, -54.9, -49.8), "RR": (-1.6, 5.3, -64.9, -58.8), "TO": (-13.5, -5.1, -50.8, -45.6),
}


def in_state(lat: float, lng: float, uf: str) -> bool:
    la0, la1, ln0, ln1 = UF_BBOX[uf]
    return la0 <= lat <= la1 and ln0 <= lng <= ln1


def overpass(query: str) -> dict:
    """Consulta a API Overpass com repetição e espera crescente (o servidor público fica lotado)."""
    body = urllib.parse.urlencode({"data": query}).encode()
    delay = 15
    for attempt in range(1, 8):
        req = urllib.request.Request(OVERPASS, data=body, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.load(resp)
        except (OSError, ValueError) as exc:
            print(f"   tentativa {attempt} falhou ({exc}); aguardando {delay}s")
            time.sleep(delay)
            delay = min(delay * 2, 120)
    raise OSError("Overpass indisponível")


def osm_record(el: dict, city: str, uf: str) -> dict | None:
    tags = el.get("tags", {})
    name = " ".join(tags.get("name", "").split())
    if not name or len(name) < 3 or any(w in name.lower() for w in PRIVATE_WORDS):
        return None
    if tags.get("access") in {"private", "no", "customers"}:
        return None
    center = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
    if center.get("lat") is None or not in_state(center["lat"], center["lon"], uf):
        return None
    leisure = tags.get("leisure", "")
    sports = [OSM_SPORTS[x.strip()] for x in tags.get("sport", "").split(";") if x.strip() in OSM_SPORTS]
    if leisure == "swimming_pool" or tags.get("sport") == "swimming":
        sports.append(N)
    if leisure == "skate_park":
        sports.append(SK)
    if leisure == "stadium" and not sports:
        sports.append(F)
    sports = list(dict.fromkeys(sports))
    if not sports or leisure not in KIND:
        return None
    street = tags.get("addr:street")
    number = tags.get("addr:housenumber")
    suburb = tags.get("addr:suburb") or tags.get("addr:neighbourhood")
    if street:
        address = f"{street}, {number}" if number else street
        address = f"{address} - {suburb}" if suburb else address
    else:
        address = f"{suburb} - {city}" if suburb else f"{city} - {uf}"
    score = PRIORITY.get(leisure, 1) + (1 if street else 0) + 0.5 * len(sports) + (1 if tags.get("website") else 0)
    return {
        "name": name[:80], "address": address[:200], "city": city, "uf": uf,
        "lat": round(float(center["lat"]), 6), "lng": round(float(center["lon"]), 6),
        "description": f"{KIND[leisure]} em {city}. Dados do OpenStreetMap. {NOTE}"[:500],
        "sports": sports, "osm": f"{el['type']}/{el['id']}", "_score": score,
    }


def run_osm(only_uf: str | None) -> None:
    existing = json.loads(OSM_FILE.read_text(encoding="utf-8")) if OSM_FILE.exists() else []
    done = {(p["city"], p["uf"]) for p in existing}
    for city, uf, cap in CITIES:
        if only_uf and uf != only_uf:
            continue
        if (city, uf) in done:
            continue  # já baixada numa execução anterior
        # o DF não tem município "Brasília" no mapa: usa o próprio Distrito Federal
        area = (
            'area["ISO3166-2"="BR-DF"]->.a;' if uf == "DF"
            else f'area["ISO3166-2"="BR-{uf}"]["admin_level"="4"]->.st;\narea["name"="{city}"]["admin_level"="8"](area.st)->.a;'
        )
        query = f"""[out:json][timeout:150];
{area}
(nwr["leisure"~"^(sports_centre|stadium|swimming_pool|pitch|track|skate_park)$"]["name"](area.a););
out center tags 3000;"""
        try:
            data = overpass(query)
        except OSError as exc:
            print(f"PULOU {city}/{uf}: {exc}")
            continue
        best: dict[str, dict] = {}
        for el in data.get("elements", []):
            rec = osm_record(el, city, uf)
            if rec and (rec["name"] not in best or rec["_score"] > best[rec["name"]]["_score"]):
                best[rec["name"]] = rec
        chosen = sorted(best.values(), key=lambda r: -r["_score"])[:cap]
        for r in chosen:
            r.pop("_score")
        existing.extend(chosen)
        # grava a cada cidade: se cair no meio, a próxima execução continua daqui
        OSM_FILE.write_text(json.dumps(existing, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{city}/{uf}: {len(data.get('elements', []))} no mapa, {len(chosen)} guardados (total {len(existing)})")
        time.sleep(4)
    print(f"\nTotal: {len(existing)} locais em {OSM_FILE.name}")


def geocode(query: str) -> dict | None:
    params = urllib.parse.urlencode(
        {"q": query, "format": "jsonv2", "addressdetails": 1, "limit": 1, "countrycodes": "br", "accept-language": "pt-BR"}
    )
    req = urllib.request.Request(f"{NOMINATIM}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        results = json.load(resp)
    return results[0] if results else None


def osm_address(addr: dict) -> str | None:
    road = addr.get("road") or addr.get("pedestrian") or addr.get("footway")
    if not road:
        # parques sem rua cadastrada: usa o bairro, se houver
        return addr.get("suburb") or addr.get("neighbourhood") or addr.get("city_district")
    number = addr.get("house_number")
    suburb = addr.get("suburb") or addr.get("neighbourhood")
    text = f"{road}, {number}" if number else road
    return f"{text} - {suburb}" if suburb else text


def run_geocode() -> None:
    found, missing = [], []
    for name, city, uf, query, sports, description, address in PLACES:
        time.sleep(1.1)  # política do Nominatim: no máximo 1 pedido por segundo
        try:
            hit = geocode(query)
        except (OSError, ValueError) as exc:  # rede fora, limite etc.: lista e segue
            missing.append((name, f"erro: {exc}"))
            continue
        if hit is None:
            missing.append((name, "não encontrado"))
            continue
        state_uf = STATE_UF.get(hit.get("address", {}).get("state", ""))
        if state_uf != uf:
            missing.append((name, f"caiu em outro estado ({hit.get('address', {}).get('state')})"))
            continue
        final_address = address or osm_address(hit.get("address", {})) or f"{city} - {uf}"
        found.append({
            "name": name[:80], "address": final_address[:200], "city": city, "uf": uf,
            "lat": round(float(hit["lat"]), 6), "lng": round(float(hit["lon"]), 6),
            "description": f"{description} {NOTE}"[:500], "sports": sports,
            "osm": f"{hit.get('osm_type')}/{hit.get('osm_id')}",
        })
        print(f"ok   {name}  ->  {hit['lat'][:9]}, {hit['lon'][:9]}  ({final_address})")
    DATA_FILE.write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{len(found)} locais gravados em {DATA_FILE.name}")
    for name, why in missing:
        print(f"FALTOU  {name}: {why}")


def run_load() -> None:
    from sqlalchemy import create_engine, text

    from app.core.config import settings

    if not DATA_FILE.exists():
        sys.exit(f"{DATA_FILE.name} não existe. Rode primeiro: python -m scripts.seed_places --geocode")
    places = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if OSM_FILE.exists():
        places += json.loads(OSM_FILE.read_text(encoding="utf-8"))
    engine = create_engine(settings.database_url)
    added = skipped = 0
    with engine.begin() as conn:
        sport_ids = {n: i for i, n in conn.execute(text("SELECT id, name FROM sports"))}
        for p in places:
            exists = conn.execute(
                text("SELECT 1 FROM places WHERE name = :n AND city = :c"), {"n": p["name"], "c": p["city"]}
            ).first()
            if exists:
                skipped += 1
                continue
            place_id = conn.execute(
                text("""INSERT INTO places (name, address, city, uf, lat, lng, description, status)
                        VALUES (:name, :address, :city, :uf, :lat, :lng, :description, 'aprovado') RETURNING id"""),
                {k: p[k] for k in ("name", "address", "city", "uf", "lat", "lng", "description")},
            ).scalar_one()
            for sport in p["sports"]:
                if sport in sport_ids:
                    conn.execute(
                        text("INSERT INTO place_sports (place_id, sport_id) VALUES (:p, :s)"),
                        {"p": place_id, "s": sport_ids[sport]},
                    )
            added += 1
    print(f"{added} locais criados, {skipped} já existiam.")


def run_clean() -> None:
    from sqlalchemy import create_engine, text

    from app.core.config import settings

    if not DATA_FILE.exists():
        sys.exit(f"{DATA_FILE.name} não existe: não sei quais locais remover.")
    places = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if OSM_FILE.exists():
        places += json.loads(OSM_FILE.read_text(encoding="utf-8"))
    engine = create_engine(settings.database_url)
    with engine.begin() as conn:
        removed = 0
        for p in places:
            # só os criados pelo script (sem usuário autor) e ainda com o mesmo nome/cidade
            removed += conn.execute(
                text("DELETE FROM places WHERE name = :n AND city = :c AND submitted_by IS NULL"),
                {"n": p["name"], "c": p["city"]},
            ).rowcount
    print(f"{removed} locais removidos.")


if __name__ == "__main__":
    osm_arg = next((a for a in sys.argv if a.startswith("--osm")), None)
    if osm_arg:
        run_osm(osm_arg.split("=")[1] if "=" in osm_arg else None)
    elif "--geocode" in sys.argv:
        run_geocode()
    elif "--clean" in sys.argv:
        run_clean()
    else:
        run_load()
