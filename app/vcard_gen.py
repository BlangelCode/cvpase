from pathlib import Path
import qrcode

from app.models import ContactInfo


def _sanitize_vcard_value(text: str, max_len: int | None = None) -> str:
    """Normaliza espacios y escapa caracteres conflictivos para vCard 3.0."""
    normalized = " ".join(text.strip().split())
    escaped = (
        normalized.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )
    if max_len is not None:
        return escaped[:max_len].strip()
    return escaped


def _build_vcard(contact: ContactInfo, note: str = "", max_note_len: int = 160) -> str:
    """Construye un bloque vCard 3.0 estándar a partir de ContactInfo."""
    full_name = _sanitize_vcard_value(contact.full_name, max_len=100)
    role_title = _sanitize_vcard_value(contact.role_title, max_len=100)
    phone = _sanitize_vcard_value(contact.phone, max_len=30)
    email = _sanitize_vcard_value(contact.email, max_len=120)
    clean_note = _sanitize_vcard_value(note, max_len=max_note_len)
    location = _sanitize_vcard_value(contact.location, max_len=30)

    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{full_name.split()[0]};{full_name.split()[1]};;;",
        f"FN:{full_name}",
        f"TITLE:{role_title}",
        f"TEL;TYPE=CELL:{phone}",
    ]

    if email:
        lines.append(f"EMAIL;TYPE=INTERNET:{email}")
    if location:
        lines.append(f"ADR;TYPE=HOME:;;{location};;;;")
    if clean_note:
        lines.append(f"NOTE:{clean_note}")

    lines.append("END:VCARD")
    return "\n".join(lines)


def _generate_qr_image(
    payload: str,
    output_path: Path,
    box_size: int = 8,
    border: int = 3,
) -> Path:
    """Genera y guarda una imagen PNG con el código QR del payload dado."""
    if not payload.strip():
        raise ValueError("El contenido para el código QR no puede estar vacío.")

    target_path = Path(output_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    image = qr.make_image(fill_color="black", back_color="white")
    with open(target_path,"wb") as obj_file:
        image.save(obj_file)
    return target_path


def generate_contact_qr(
    contact: ContactInfo,
    output_path: Path,
    note: str = "",
    max_note_len: int = 160,
) -> Path:
    """Atajo que construye la vCard del contacto y guarda su imagen QR. Esta es la función que debe de ejecutar el programa"""
    vcard_text = _build_vcard(contact=contact, note=note, max_note_len=max_note_len)
    return _generate_qr_image(payload=vcard_text, output_path=output_path)