# NBrain MENA EMVCo Payment QR Toolkit — Meeza, InstaPay, mada & Jaywan + MCP

**Built by [Eng. Nadeem Mohamed Badr Eldin](https://nadeembadr.com) at [NBrain (`nbra.in`)](https://nbra.in)** — complementing NBrain's tax e-invoicing suite (`ZATCA`, `Egypt ETA`, `UAE Peppol`) with **MENA National Banking Payment QR** inspection and generation.

## Supported MENA Payment Rails
- **Egypt (`EG` / `818 EGP`)** — CBE Meeza Digital & InstaPay Merchant-Presented QR
- **Saudi Arabia (`SA` / `682 SAR`)** — SAMA mada National QR
- **United Arab Emirates (`AE` / `784 AED`)** — CBUAE Jaywan & Aani QR
- **Bahrain (`BH` / `048 BHD` 3-decimal)**, **Oman (`OM` / `512 OMR` 3-decimal)**, **Jordan (`JO` / `400 JOD` 3-decimal)**, **Kuwait (`KW`)**, **Qatar (`QA`)**
- Full **Tag 64 Arabic Language Template** (`00=ar`, Arabic Merchant Name, Arabic City) + **ISO/IEC 13239 CRC-16/CCITT-FALSE** (`0x1021`, `0xFFFF`) + exact `Decimal` currency quantization.

## Run Tests
```bash
python -m unittest discover -s tests -v
```
