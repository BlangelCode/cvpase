from pathlib import Path
from PIL import Image
import pytest

from app.models import ContactInfo
from app.vcard_gen import _build_vcard, generate_contact_qr, _generate_qr_image


def test_build_vcard_contains_expected_fields():
    contact = ContactInfo(
        full_name="Ana Pérez",
        role_title="Soporte Técnico",
        phone="+58 412-555-0199",
        email="ana@correo.com",
        location="Valencia",
    )
    vcard = _build_vcard(contact, note="Disponibilidad inmediata para soporte y redes.")

    assert "BEGIN:VCARD" in vcard
    assert "VERSION:3.0" in vcard
    assert "FN:Ana Pérez" in vcard
    assert "TITLE:Soporte Técnico" in vcard
    assert "TEL;TYPE=CELL:+58 412-555-0199" in vcard
    assert "EMAIL;TYPE=INTERNET:ana@correo.com" in vcard
    assert "NOTE:Disponibilidad inmediata para soporte y redes." in vcard
    assert vcard.endswith("END:VCARD")


def test_generate_contact_qr_creates_valid_png(tmp_path: Path):
    contact = ContactInfo(
        full_name="Luis Gómez",
        role_title="Electricista",
        phone="0414-1234567",
    )
    out_file = tmp_path / "qr_contacto.png"
    result_path = generate_contact_qr(contact=contact, output_path=out_file)

    assert result_path.exists()
    assert result_path.stat().st_size > 0

    with Image.open(result_path) as img:
        assert img.format == "PNG"
        assert img.width > 0 and img.height > 0


def test_generate_qr_image_rejects_empty_payload(tmp_path: Path):
    with pytest.raises(ValueError):
        _generate_qr_image("   ", tmp_path / "empty.png")