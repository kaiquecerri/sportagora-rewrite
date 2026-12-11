"""Upload de imagens: valida, normaliza e salva em disco.

Segurança (o arquivo vem de um usuário, então nada nele é confiável):
- O tipo é decidido pelo CONTEÚDO (Pillow), nunca pelo nome ou pelo Content-Type enviado.
- A imagem é decodificada e gravada de novo em WebP: isso descarta EXIF (GPS!),
  metadados e qualquer carga escondida no arquivo original.
- Tamanho em bytes e em pixels são limitados (contra "decompression bomb").
- O nome do arquivo é gerado por nós (uuid): o nome enviado nunca é usado.
"""
import enum
import os
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.exceptions import ImageTooLargeError, InvalidImageError
from app.services import moderation

PUBLIC_PREFIX = "/uploads"
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # ~ 6300 x 6300; acima disso recusamos antes de decodificar
WEBP_QUALITY = 82

# Pillow já avisa/erra em imagens gigantes; deixamos o limite explícito e menor que o padrão.
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class Kind(enum.Enum):
    """Tipos de imagem: (pasta, tamanho final). A imagem é recortada (cover) exatamente nesse tamanho."""

    AVATAR = ("avatars", (512, 512))
    USER_BANNER = ("user-banners", (1600, 400))
    EVENT_BANNER = ("events", (1280, 720))
    SPORT_ICON = ("sports", (256, 256))
    SPORT_BANNER = ("sport-banners", (1600, 500))
    SPONSOR_LOGO = ("sponsors", (400, 200))
    GALLERY = ("gallery", (1280, 960))

    @property
    def folder(self) -> str:
        return self.value[0]

    @property
    def size(self) -> tuple[int, int]:
        return self.value[1]


def upload_root() -> Path:
    return Path(settings.upload_dir).resolve()


def read_limited(stream, max_bytes: int | None = None) -> bytes:
    """Lê o upload sem aceitar mais que o limite (não carrega arquivos gigantes na memória)."""
    limit = max_bytes if max_bytes is not None else settings.max_upload_mb * 1024 * 1024
    data = stream.read(limit + 1)
    if len(data) > limit:
        raise ImageTooLargeError(f"A imagem passa do limite de {limit // (1024 * 1024)} MB")
    return data


def process(data: bytes, kind: Kind) -> bytes:
    """Valida e converte para WebP no tamanho do tipo. Levanta InvalidImageError se não for imagem."""
    if not data:
        raise InvalidImageError("Arquivo vazio")
    try:
        with Image.open(BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise InvalidImageError("Formato não suportado: envie JPEG, PNG ou WebP")
            width, height = probe.size
            if width * height > MAX_PIXELS:
                raise InvalidImageError("Imagem com dimensões grandes demais")
            image = ImageOps.exif_transpose(probe)  # respeita a rotação da câmera
            image.load()  # decodifica de verdade: arquivo corrompido falha aqui
    except InvalidImageError:
        raise
    except Image.DecompressionBombError as exc:  # o Pillow recusa ao abrir, antes de decodificar
        raise InvalidImageError("Imagem com dimensões grandes demais") from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise InvalidImageError("O arquivo não é uma imagem válida") from exc

    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    image = image.convert("RGBA" if has_alpha else "RGB")
    image = ImageOps.fit(image, kind.size, method=Image.Resampling.LANCZOS)

    out = BytesIO()
    image.save(out, format="WEBP", quality=WEBP_QUALITY, method=4)  # sem exif/metadados
    return out.getvalue()


def save(data: bytes, kind: Kind) -> str:
    """Processa e grava. Devolve o caminho público (ex.: /uploads/avatars/ab12.webp)."""
    content = process(data, kind)
    if kind is not Kind.GALLERY and moderation.scan(content).reject:
        raise InvalidImageError("Imagem não permitida")
    folder = upload_root() / kind.folder
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.webp"
    tmp = folder / f".{name}.tmp"
    tmp.write_bytes(content)
    os.replace(tmp, folder / name)  # gravação atômica: ninguém lê arquivo pela metade
    return f"{PUBLIC_PREFIX}/{kind.folder}/{name}"


def delete(public_path: str | None) -> None:
    """Apaga um arquivo enviado antes. Ignora caminhos de fora da pasta de uploads."""
    if not public_path or not public_path.startswith(PUBLIC_PREFIX + "/"):
        return
    root = upload_root()
    target = (root / public_path[len(PUBLIC_PREFIX) + 1 :]).resolve()
    if root not in target.parents:  # bloqueia ../ e links para fora
        return
    target.unlink(missing_ok=True)
