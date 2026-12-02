"""Render redacted, previously observed HTTP client results with local Chrome.

Input must be a JSON export from the synthetic EC2 probe, with secrets already
redacted. The resulting PNG is a rendering of the recorded HTTP exchange,
not a Swagger Try it out run or a simulated backend response.
"""

import argparse
import html
import json
import subprocess
import tempfile
from pathlib import Path


CASES = {
    "INT-01-signed-qr": ("INT-01-qr-real-2026-12-02.png", '{"qrToken":"[REDACTED]"}'),
    "INT-01-invalid-qr": ("INT-01-qr-invalido-2026-12-02.png", '{"qrToken":"invalid.synthetic.token"}'),
    "INT-02-manual": ("INT-02-codigo-real-2026-12-02.png", '{"bookingCode":"[CÓDIGO SINTÉTICO]"}'),
    "INT-03-invalid-code": ("INT-03-rechazo-real-2026-12-02.png", '{"bookingCode":"SAL-AAAAAAAAAA"}'),
    "INT-04-future-reservation": ("INT-04-anticipado-fallo-2026-12-02.png", '{"bookingCode":"[CÓDIGO SINTÉTICO FUTURO]"}'),
    "INT-04-cancelled-check-in": ("INT-04-cancelada-fallo-2026-12-02.png", '{"bookingCode":"[CÓDIGO SINTÉTICO CANCELADO]"}'),
    "INT-05-outside-tolerance": ("INT-05-fuera-tolerancia-2026-12-02.png", '{"bookingCode":"[CÓDIGO SINTÉTICO VENCIDO]"}'),
    "INT-06-duplicate": ("INT-06-duplicado-2026-12-02.png", '{"bookingCode":"[CÓDIGO SINTÉTICO YA USADO]"}'),
    "INT-07-entries": ("INT-07-cola-2026-12-02.png", None),
    "INT-07-after-absent": ("INT-07-cola-tras-ausencia-2026-12-02.png", None),
    "INT-08-call-next": ("INT-08-llamar-2026-12-02.png", None),
    "INT-09-after": ("INT-09-atendido-2026-12-02.png", None),
    "INT-10-absent": ("INT-10-ausente-2026-12-02.png", None),
    "INT-11-before": ("INT-11-cupo-antes-2026-12-02.png", None),
    "INT-11-cancel": ("INT-11-cancelacion-2026-12-02.png", None),
    "INT-11-after": ("INT-11-cupo-despues-2026-12-02.png", None),
    "INT-12-read": ("INT-12-regla-original-2026-12-02.png", None),
    "INT-12-idempotent-update": ("INT-12-regla-guardada-2026-12-02.png", "[mismos valores obtenidos con GET /config]"),
    "INT-12-read-after": ("INT-12-regla-posterior-2026-12-02.png", None),
    "INT-13-offers": ("INT-13-oferta-2026-12-02.png", None),
    "INT-13-reject": ("INT-13-rechazo-2026-12-02.png", None),
    "INT-13-after-reject": ("INT-13-reoferta-2026-12-02.png", None),
    "INT-14-staff-config": ("INT-14-admision-config-2026-12-02.png", "[mismos valores obtenidos con GET /config]"),
    "INT-14-patient-config-denied": ("INT-14-rol-403-2026-12-02.png", "[mismos valores obtenidos con GET /config]"),
    "INT-15-dashboard": ("INT-15-indicadores-2026-12-02.png", None),
    "INT-15-report": ("INT-15-reporte-2026-12-02.png", None),
}


def render(event, date_utc, body, output, chrome):
    response = html.escape(json.dumps(event["response"], ensure_ascii=False, indent=2))
    request = html.escape(body if body is not None else "(sin cuerpo)")
    page = f"""<!doctype html><html lang="es"><meta charset="utf-8"><style>
      body{{background:#101820;color:#e4eef7;font:18px system-ui;margin:48px}}
      h1{{color:#69dbb2;font-size:26px;margin-bottom:12px}}
      p{{color:#b2c5d8}}pre{{white-space:pre-wrap;word-break:break-word;
      background:#1c3040;border:1px solid #33546a;padding:20px;border-radius:6px;
      font:16px/1.45 monospace;max-height:350px;overflow:hidden}}
      b{{color:#79e8ae}}small{{display:block;color:#a5b8c8;margin-top:18px}}
    </style><h1>Prueba HTTP real — {html.escape(event['case'])}</h1>
      <p>Cliente automático, EC2 SaludYa · {html.escape(date_utc)} (UTC)</p>
      <p><b>{html.escape(event['method'])}</b> /api/v1{html.escape(event['path'])}</p>
      <p>Petición sintética sanitizada</p><pre>{request}</pre>
      <p>Respuesta observada · HTTP <b>{event['http']}</b></p><pre>{response}</pre>
      <small>Visualización de la respuesta registrada, no captura de Swagger Try it out.
      No incluye contraseñas, tokens, códigos de correo ni datos de pacientes reales.</small></html>"""
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "exchange.html"
        source.write_text(page, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--disable-dev-shm-usage", "--hide-scrollbars", "--window-size=1320,950",
                        f"--screenshot={output}", source.as_uri()], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="JSON sanitizado de las peticiones ejecutadas")
    parser.add_argument("--chrome", default="/usr/bin/google-chrome")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    run = json.loads(args.input.read_text(encoding="utf-8"))
    # Only explicitly selected records from the synthetic fixture are published.
    selected = [item for item in run["observations"] if item["case"] in CASES]
    (root / "tb2-http-observations-2026-12-02.json").write_text(
        json.dumps({"date_utc": run["date_utc"], "environment": run["environment"],
                    "fixture": run["fixture"], "observations": selected}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    for event in selected:
        filename, body = CASES[event["case"]]
        render(event, run["date_utc"], body, root / filename, args.chrome)
    print(f"{len(selected)} captures from real sanitized HTTP observations")


if __name__ == "__main__":
    main()
