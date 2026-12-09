"""Serviço de imagens: validação, normalização e gravação em disco."""
from io import BytesIO

import pytest
from PIL import Image

from app.core.config import settings
from app.core.exceptions import ImageTooLargeError, InvalidImageError
from app.services import images
from app.services.images import Kind
from tests.imaging import make_image


def _open(data: bytes) -> Image.Image:
    return Image.open(BytesIO(data))


# ---------- process ----------
@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_accepts_allowed_formats_and_outputs_webp_in_the_kind_size(fmt):
    out = images.process(make_image(fmt, (900, 300)), Kind.AVATAR)
    result = _open(out)
    assert result.format == "WEBP"
    assert result.size == Kind.AVATAR.size == (512, 512)


@pytest.mark.parametrize("kind", list(Kind))
def test_every_kind_produces_exactly_its_size(kind):
    assert _open(images.process(make_image("PNG", (700, 900)), kind)).size == kind.size


def test_small_images_are_scaled_up_to_the_kind_size():
    assert _open(images.process(make_image("PNG", (50, 50)), Kind.EVENT_BANNER)).size == (1280, 720)


def test_transparency_is_preserved():
    half_transparent = (200, 30, 40, 100)
    out = _open(images.process(make_image("PNG", (100, 100), "RGBA", color=half_transparent), Kind.SPORT_ICON))
    assert out.mode == "RGBA"
    assert out.getpixel((128, 128))[3] < 255


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"isto nao e uma imagem",
        b"<html><script>alert(1)</script></html>",
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b"GIF89a" + b"\x00" * 50,
        b"\xff\xd8\xff\xe0" + b"lixo" * 20,  # começa como JPEG mas está corrompido
    ],
)
def test_rejects_things_that_are_not_valid_images(data):
    with pytest.raises(InvalidImageError):
        images.process(data, Kind.AVATAR)


@pytest.mark.parametrize("fmt", ["GIF", "BMP", "TIFF"])
def test_rejects_real_images_in_unsupported_formats(fmt):
    with pytest.raises(InvalidImageError, match="Formato não suportado"):
        images.process(make_image(fmt, (50, 50)), Kind.AVATAR)


def test_truncated_file_is_rejected():
    valid = make_image("JPEG", (400, 400))
    with pytest.raises(InvalidImageError):
        images.process(valid[: len(valid) // 2], Kind.AVATAR)


def test_pixel_bomb_is_rejected_before_decoding():
    # 100 milhões de pixels em ~12 KB de arquivo: pequeno no disco, enorme na memória
    bomb = make_image("PNG", (10_000, 10_000), "1")
    assert len(bomb) < 1_000_000
    with pytest.raises(InvalidImageError, match="grandes demais"):
        images.process(bomb, Kind.AVATAR)


def test_exif_metadata_including_gps_is_stripped():
    exif = Image.Exif()
    exif[0x010F] = "CameraMaker"  # Make
    exif[0x8825] = {1: "S", 2: (23.0, 33.0, 0.0)}  # bloco GPS
    out = _open(images.process(make_image("JPEG", (200, 200), exif=exif), Kind.AVATAR))
    assert dict(out.getexif()) == {}
    assert "exif" not in out.info


# ---------- read_limited ----------
def test_read_limited_accepts_up_to_the_limit_and_rejects_above():
    assert images.read_limited(BytesIO(b"x" * 10), max_bytes=10) == b"x" * 10
    with pytest.raises(ImageTooLargeError):
        images.read_limited(BytesIO(b"x" * 11), max_bytes=10)


def test_read_limited_uses_the_configured_default(monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    images.read_limited(BytesIO(b"x" * 1024 * 1024))
    with pytest.raises(ImageTooLargeError):
        images.read_limited(BytesIO(b"x" * (1024 * 1024 + 1)))


# ---------- save / delete ----------
def test_save_writes_a_webp_file_and_returns_the_public_path(uploads):
    path = images.save(make_image("PNG"), Kind.AVATAR)
    assert path.startswith("/uploads/avatars/") and path.endswith(".webp")
    file = uploads / path.removeprefix("/uploads/")
    assert file.is_file()
    assert Image.open(file).format == "WEBP"
    assert [p.name for p in file.parent.iterdir()] == [file.name]  # nenhum .tmp sobrando


def test_saved_names_are_generated_not_taken_from_the_upload(uploads):
    a = images.save(make_image("PNG"), Kind.AVATAR)
    b = images.save(make_image("PNG"), Kind.AVATAR)
    assert a != b


def test_save_of_an_invalid_image_writes_nothing(uploads):
    with pytest.raises(InvalidImageError):
        images.save(b"lixo", Kind.AVATAR)
    assert list(uploads.rglob("*.*")) == []


def test_delete_removes_the_file(uploads):
    path = images.save(make_image("PNG"), Kind.AVATAR)
    images.delete(path)
    assert not (uploads / path.removeprefix("/uploads/")).exists()


def test_delete_ignores_none_missing_and_foreign_paths(uploads):
    images.delete(None)
    images.delete("")
    images.delete("/uploads/avatars/nao-existe.webp")
    images.delete("https://outro-site.com/uploads/x.webp")


def test_delete_never_leaves_the_uploads_folder(uploads, tmp_path_factory):
    outside = tmp_path_factory.mktemp("fora") / "segredo.txt"
    outside.write_text("nao apague")
    # o diretório de uploads é um irmão de "outside": ../ levaria até ele
    uploads_root = images.upload_root()
    relative = "../" * len(uploads_root.parts) + str(outside).replace("\\", "/").lstrip("/")
    images.delete(f"/uploads/{relative}")
    images.delete("/uploads/../segredo.txt")
    assert outside.read_text() == "nao apague"
