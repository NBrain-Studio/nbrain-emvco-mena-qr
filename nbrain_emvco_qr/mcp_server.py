"""MCP Server (JSON-RPC 2.0 over stdio) for NBrain MENA EMVCo Payment QR Inspector & Generator."""
from __future__ import annotations

import json
import sys
from typing import Any

from .engine import (
    crc16_ccitt_false,
    generate_mena_payment_qr,
    parse_emvco_qr,
    validate_mena_payment_qr,
)

TOOLS = [
    {
        "name": "validate_mena_payment_qr",
        "description": "Parse and validate an EMVCo Merchant Payment QR (Egypt Meeza/InstaPay, Saudi mada, UAE Jaywan, Bahrain, Oman, Jordan) including CRC-16/CCITT-FALSE and byte offsets.",
        "inputSchema": {
            "type": "object",
            "properties": {"qr_string": {"type": "string"}},
            "required": ["qr_string"],
        },
    },
    {
        "name": "generate_mena_payment_qr",
        "description": "Generate a compliant MENA EMVCo Merchant QR string with exact Decimal currency quantization, Arabic Tag 64 support, and CRC-16 checksum.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "country": {"type": "string", "description": "EG, SA, AE, BH, OM, JO, KW, or QA"},
                "merchant_id": {"type": "string"},
                "merchant_name": {"type": "string"},
                "merchant_city": {"type": "string"},
                "mcc": {"type": "string", "default": "5411"},
                "amount": {"type": "string"},
                "reference_id": {"type": "string"},
                "arabic_merchant_name": {"type": "string"},
                "arabic_city": {"type": "string"},
            },
            "required": ["country", "merchant_id", "merchant_name", "merchant_city"],
        },
    },
    {
        "name": "verify_crc16_ccitt",
        "description": "Compute ISO/IEC 13239 CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) over any payload string.",
        "inputSchema": {
            "type": "object",
            "properties": {"payload": {"type": "string"}},
            "required": ["payload"],
        },
    },
]


def handle_rpc(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    rid = req.get("id")
    params = req.get("params") or {}
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "nbrain-emvco-mena-qr", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "validate_mena_payment_qr":
                res: Any = validate_mena_payment_qr(args["qr_string"])
            elif name == "generate_mena_payment_qr":
                res = {"qr_string": generate_mena_payment_qr(**args)}
                res["validation"] = validate_mena_payment_qr(res["qr_string"])
            elif name == "verify_crc16_ccitt":
                res = {"crc16_hex": crc16_ccitt_false(args["payload"])}
            else:
                raise ValueError(f"Unknown tool: {name}")
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    if "--help" in sys.argv:
        print("NBrain MENA EMVCo Payment QR MCP Server (stdio). Website: https://nbra.in")
        return
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_rpc(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
