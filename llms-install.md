# Install NBrain MENA EMVCo Payment QR MCP Server

Zero-dependency Python 3.10+ MCP server for parsing, generating, and verifying MENA EMVCo Merchant-Presented Payment QR codes (`Egypt Meeza / InstaPay`, `Saudi mada`, `UAE Jaywan / Aani`, `Bahrain BenefitPay`, `Oman Mala'a`, `Jordan CliQ`).

## Quick Setup

```bash
git clone https://github.com/NBrain-Studio/nbrain-emvco-mena-qr.git
cd nbrain-emvco-mena-qr
pip install -e .
```

```json
{
  "mcpServers": {
    "nbrain-emvco-mena-qr": {
      "command": "python",
      "args": ["-m", "nbrain_emvco_qr.mcp_server"]
    }
  }
}
```
