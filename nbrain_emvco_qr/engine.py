"""EMVCo QRCPS-MPM v1.1 Recursive TLV Parser, Exact-Decimal Generator, CRC-16/CCITT-FALSE Verifier,
and Byte-Offset X-Ray Inspector for MENA National Payment Rails:
- Egypt CBE: Meeza Digital & InstaPay Merchant QR (EG / 818 EGP)
- Saudi SAMA: mada & Saudi National QR (SA / 682 SAR)
- UAE CBUAE: Jaywan & Aani National QR (AE / 784 AED)
- Bahrain BenefitPay (BH / 048 BHD), Oman Mala'a (OM / 512 OMR), Jordan CliQ/JoMoPay (JO / 400 JOD)

Author: Eng. Nadeem Mohamed Badr Eldin (https://nadeembadr.com | https://nbra.in)
License: MIT
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

MENA_PAYMENT_RAILS: dict[str, dict[str, str]] = {
    "EG": {"currency_num": "818", "currency_code": "EGP", "rail": "Egypt CBE Meeza Digital / InstaPay QR", "gui_default": "eg.gov.cbe.meeza"},
    "SA": {"currency_num": "682", "currency_code": "SAR", "rail": "Saudi SAMA mada National QR", "gui_default": "sa.gov.sama.mada"},
    "AE": {"currency_num": "784", "currency_code": "AED", "rail": "UAE CBUAE Jaywan / Aani QR", "gui_default": "ae.gov.cbuae.aani"},
    "BH": {"currency_num": "048", "currency_code": "BHD", "rail": "Bahrain BenefitPay QR", "gui_default": "bh.benefit"},
    "OM": {"currency_num": "512", "currency_code": "OMR", "rail": "Oman Central Bank Mala'a QR", "gui_default": "om.gov.cbo.qr"},
    "JO": {"currency_num": "400", "currency_code": "JOD", "rail": "Jordan JoPACC CliQ / JoMoPay QR", "gui_default": "jo.jopacc.cliq"},
    "KW": {"currency_num": "414", "currency_code": "KWD", "rail": "Kuwait KNET QR", "gui_default": "kw.com.knet"},
    "QA": {"currency_num": "634", "currency_code": "QAR", "rail": "Qatar QCB Fawran QR", "gui_default": "qa.gov.qcb.fawran"},
}

TAG_NAMES: dict[str, str] = {
    "00": "Payload Format Indicator",
    "01": "Point of Initiation Method",
    "52": "Merchant Category Code (MCC)",
    "53": "Transaction Currency (ISO 4217)",
    "54": "Transaction Amount",
    "55": "Tip or Convenience Indicator",
    "58": "Country Code (ISO 3166-1 alpha-2)",
    "59": "Merchant Name (Latin)",
    "60": "Merchant City (Latin)",
    "61": "Postal Code",
    "62": "Additional Data Field Template",
    "63": "CRC-16/CCITT-FALSE Checksum",
    "64": "Merchant Information — Language Template (Arabic)",
}


def crc16_ccitt_false(payload_ascii: str) -> str:
    """Compute ISO/IEC 13239 CRC-16/CCITT-FALSE (poly=0x1021, init=0xFFFF, xorOut=0x0000) as 4 uppercase hex chars."""
    crc = 0xFFFF
    data = payload_ascii.encode("utf-8")
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _parse_tlv_stream(s: str, base_offset: int = 0, nested_capable: bool = True) -> list[dict[str, Any]]:
    idx = 0
    n = len(s)
    nodes: list[dict[str, Any]] = []
    while idx < n:
        if idx + 4 > n:
            raise ValueError(f"Truncated EMVCo TLV header at char offset {base_offset + idx}")
        tag = s[idx : idx + 2]
        len_str = s[idx + 2 : idx + 4]
        if not len_str.isdigit():
            raise ValueError(f"Non-numeric TLV length '{len_str}' for tag '{tag}' at offset {base_offset + idx}")
        val_len = int(len_str)
        val_start = idx + 4
        val_end = val_start + val_len
        if val_end > n:
            raise ValueError(f"Tag '{tag}' declares length {val_len} exceeding payload end ({n - val_start} chars left)")
        value = s[val_start:val_end]
        tag_int = int(tag) if tag.isdigit() else -1
        is_template = nested_capable and ((26 <= tag_int <= 51) or tag in ("62", "64") or (80 <= tag_int <= 99))
        children = None
        if is_template and value:
            try:
                children = _parse_tlv_stream(value, base_offset + val_start, nested_capable=False)
            except ValueError:
                children = None

        label = TAG_NAMES.get(tag)
        if label is None:
            if 26 <= tag_int <= 51:
                label = f"Merchant Account Information (Slot {tag})"
            else:
                label = f"Tag {tag}"

        nodes.append(
            {
                "tag": tag,
                "label": label,
                "length": val_len,
                "value": value,
                "char_offset": base_offset + idx,
                "raw_slice": s[idx:val_end],
                "children": children,
            }
        )
        idx = val_end
    return nodes


def parse_emvco_qr(qr_string: str) -> dict[str, Any]:
    """Parse an EMVCo Merchant QR string into full TLV hierarchy, byte/char offsets, and CRC verification."""
    raw = (qr_string or "").strip()
    if len(raw) < 12:
        raise ValueError("EMVCo QR string is too short (<12 chars).")
    nodes = _parse_tlv_stream(raw, base_offset=0, nested_capable=True)
    crc_node = nodes[-1] if nodes else None
    crc_valid = False
    expected_crc = None
    actual_crc = None
    if crc_node and crc_node["tag"] == "63" and crc_node["length"] == 4:
        actual_crc = crc_node["value"].upper()
        expected_crc = crc16_ccitt_false(raw[:-4])
        crc_valid = actual_crc == expected_crc

    by_tag = {nd["tag"]: nd["value"] for nd in nodes}
    country = by_tag.get("58", "").upper()
    rail_info = MENA_PAYMENT_RAILS.get(country, {})
    return {
        "payload_length": len(raw),
        "crc_valid": crc_valid,
        "actual_crc": actual_crc,
        "expected_crc": expected_crc,
        "country": country,
        "detected_rail": rail_info.get("rail", "Generic EMVCo Merchant QR"),
        "currency_numeric": by_tag.get("53"),
        "amount": by_tag.get("54"),
        "merchant_name": by_tag.get("59"),
        "merchant_city": by_tag.get("60"),
        "initiation_mode": "dynamic" if by_tag.get("01") == "12" else ("static" if by_tag.get("01") == "11" else "unknown"),
        "nodes": nodes,
    }


def _tlv(tag: str, val: str) -> str:
    if len(val) > 99:
        raise ValueError(f"EMVCo TLV value for tag {tag} exceeds 99 characters ({len(val)}).")
    return f"{tag}{len(val):02d}{val}"


def generate_mena_payment_qr(
    country: str,
    merchant_id: str,
    merchant_name: str,
    merchant_city: str,
    mcc: str = "5411",
    amount: str | Decimal | None = None,
    reference_id: str | None = None,
    arabic_merchant_name: str | None = None,
    arabic_city: str | None = None,
    dynamic: bool = True,
) -> str:
    """Generate a standards-compliant MENA EMVCo Payment QR string with exact Decimal formatting and CRC-16."""
    c_code = country.strip().upper()
    if c_code not in MENA_PAYMENT_RAILS:
        raise ValueError(f"Unsupported MENA country '{country}'. Supported: {', '.join(sorted(MENA_PAYMENT_RAILS))}")
    rail = MENA_PAYMENT_RAILS[c_code]

    mai_sub = _tlv("00", rail["gui_default"]) + _tlv("01", merchant_id.strip())
    parts = [
        _tlv("00", "01"),
        _tlv("01", "12" if (dynamic or amount is not None) else "11"),
        _tlv("26", mai_sub),
        _tlv("52", mcc.strip()),
        _tlv("53", rail["currency_num"]),
    ]
    if amount is not None and str(amount).strip() != "":
        try:
            dec_amt = Decimal(str(amount).strip())
        except InvalidOperation as exc:
            raise ValueError(f"Invalid financial amount '{amount}'") from exc
        if dec_amt <= Decimal("0"):
            raise ValueError("Transaction amount must be strictly positive.")
        amt_places = Decimal("0.001") if c_code in ("BH", "OM", "JO", "KW") else Decimal("0.01")
        parts.append(_tlv("54", str(dec_amt.quantize(amt_places))))

    parts.extend(
        [
            _tlv("58", c_code),
            _tlv("59", merchant_name.strip()[:25]),
            _tlv("60", merchant_city.strip()[:15]),
        ]
    )
    if reference_id:
        parts.append(_tlv("62", _tlv("05", reference_id.strip()[:25])))
    if arabic_merchant_name:
        ar_sub = _tlv("00", "ar") + _tlv("01", arabic_merchant_name.strip()[:25])
        if arabic_city:
            ar_sub += _tlv("02", arabic_city.strip()[:15])
        parts.append(_tlv("64", ar_sub))

    body_with_crc_header = "".join(parts) + "6304"
    crc = crc16_ccitt_false(body_with_crc_header)
    return body_with_crc_header + crc


def validate_mena_payment_qr(qr_string: str) -> dict[str, Any]:
    """Run full structural, currency-country alignment, MCC, Decimal amount, and CRC-16 compliance checks."""
    try:
        parsed = parse_emvco_qr(qr_string)
    except ValueError as exc:
        return {"valid": False, "errors": [str(exc)], "warnings": [], "parsed": None}
    by_tag = {nd["tag"]: nd["value"] for nd in parsed["nodes"]}
    errors: list[str] = []
    warnings: list[str] = []

    if by_tag.get("00") != "01":
        errors.append("Tag 00 (Payload Format Indicator) must be '01' at offset 0.")
    if parsed["nodes"] and parsed["nodes"][0]["tag"] != "00":
        errors.append("Tag 00 must be the very first TLV element in the QR payload.")
    if not parsed["crc_valid"]:
        errors.append(f"CRC-16/CCITT-FALSE mismatch in Tag 63: got {parsed['actual_crc']}, expected {parsed['expected_crc']}.")

    has_mai = any(nd["tag"].isdigit() and 26 <= int(nd["tag"]) <= 51 for nd in parsed["nodes"])
    if not has_mai:
        errors.append("Missing Merchant Account Information template (Tags 26..51) for Meeza/InstaPay/mada/Jaywan.")

    for req_t in ("52", "53", "58", "59", "60"):
        if req_t not in by_tag or not by_tag[req_t].strip():
            errors.append(f"Missing mandatory Tag {req_t} ({TAG_NAMES.get(req_t, req_t)}).")

    mcc = by_tag.get("52", "")
    if mcc and (len(mcc) != 4 or not mcc.isdigit()):
        errors.append(f"Tag 52 (MCC '{mcc}') must be a 4-digit ISO 18245 merchant category code.")

    country = parsed["country"]
    if country in MENA_PAYMENT_RAILS:
        exp_curr = MENA_PAYMENT_RAILS[country]["currency_num"]
        if by_tag.get("53") and by_tag["53"] != exp_curr:
            warnings.append(
                f"Country '{country}' typically uses ISO-4217 numeric '{exp_curr}' ({MENA_PAYMENT_RAILS[country]['currency_code']}), found '{by_tag.get('53')}'."
            )

    if "54" in by_tag:
        try:
            d = Decimal(by_tag["54"])
            if d <= 0:
                errors.append("Tag 54 (Transaction Amount) must be > 0.")
        except InvalidOperation:
            errors.append(f"Tag 54 ('{by_tag['54']}') is not a valid decimal number.")

    if "64" not in by_tag:
        warnings.append("Optional Tag 64 (Arabic Language Merchant Name Template) not present; recommended for MENA banking apps.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "parsed": parsed,
    }
