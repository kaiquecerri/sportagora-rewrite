"""Robô de moderação de imagens.

Primeira triagem automática: mede quanto da imagem tem cor de pele (faixa YCbCr clássica).
É uma heurística simples, SEM modelo de IA: pega nudez explícita óbvia, mas também acusa
fotos inocentes (praia, rosto em close) e deixa passar o que não é pele. Por isso:
- fotos de galeria acusadas NÃO são recusadas: ficam retidas para um humano decidir;
- logos/banners/avatares só são recusados num exagero (quase tudo pele).
Quando houver um serviço de moderação de verdade (modelo ou API), troque `scan`.
"""
from dataclasses import dataclass
from io import BytesIO

from PIL import Image

REVIEW_RATIO = 0.55  # galeria: acima disso vai para revisão humana
REJECT_RATIO = 0.85  # logos, banners e avatares: acima disso é recusada


@dataclass(frozen=True)
class Scan:
    skin_ratio: float

    @property
    def needs_review(self) -> bool:
        return self.skin_ratio >= REVIEW_RATIO

    @property
    def reject(self) -> bool:
        return self.skin_ratio >= REJECT_RATIO


def scan(data: bytes) -> Scan:
    """Devolve a fração (0..1) de pixels com cor de pele. Imagem ilegível conta como 0 (a validação de formato é outra)."""
    try:
        with Image.open(BytesIO(data)) as img:
            small = img.convert("RGB").resize((64, 64))
            raw = small.convert("YCbCr").tobytes()
    except Exception:  # noqa: BLE001
        return Scan(0.0)
    pixels = [(raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)]
    skin = sum(1 for cb, cr in pixels if 77 <= cb <= 127 and 133 <= cr <= 173)
    # fundos brancos/pretos/cinza (cb=cr=128) não são pele: cr>=133 já os exclui
    return Scan(skin / len(pixels))
