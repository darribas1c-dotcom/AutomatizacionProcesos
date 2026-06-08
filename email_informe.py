import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from datetime import date

import pandas as pd

_REMITENTE = "darribas1c@gmail.com"
_DESTINATARIO = "darribas1c@gmail.com"
_APP_PASSWORD = "bbxlveojlsctcxuk"
_SMTP_HOST = "smtp.gmail.com"
_SMTP_PORT = 587

_MESES_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}


def _construir_html(df: pd.DataFrame, fecha: date) -> str:
    n_ofertas = len(df)
    precio_medio = df["precio"].mean()

    mejores = (
        df.groupby("destino")["precio"]
        .min()
        .reset_index()
        .sort_values("precio")
        .reset_index(drop=True)
    )
    destino_mas_barato = mejores.loc[0, "destino"]
    precio_mas_barato = mejores.loc[0, "precio"]

    top10 = df.nsmallest(10, "precio").reset_index(drop=True)
    mes_str = _MESES_ES[fecha.month]

    _MEDALLAS = {0: "&#129351; ", 1: "&#129352; ", 2: "&#129353; "}

    filas_ranking = ""
    for i, row in top10.iterrows():
        bg = "#f0f7ff" if i % 2 == 0 else "#ffffff"
        pos = _MEDALLAS.get(i, "")
        directo_val = str(row.get("directo", "")).lower()
        tipo = "Directo" if directo_val in ("true", "sí", "si", "1") else "Con escala"
        filas_ranking += (
            f'<tr style="background-color:{bg}">'
            f'<td style="padding:8px 12px;font-weight:bold;color:#1F4E78">{pos}#{i+1}</td>'
            f'<td style="padding:8px 12px">Madrid &rarr; {row["destino"]}</td>'
            f'<td style="padding:8px 12px;text-align:center">{row["hora_salida"]} &rarr; {row["hora_llegada"]}</td>'
            f'<td style="padding:8px 12px;text-align:center;color:#555">{row["duracion"]}</td>'
            f'<td style="padding:8px 12px;text-align:center;color:#555">{row["operador"]}</td>'
            f'<td style="padding:8px 12px;text-align:center">{tipo}</td>'
            f'<td style="padding:8px 12px;text-align:right;font-weight:bold;color:#c0392b">{row["precio"]:.2f}&nbsp;&euro;</td>'
            f'</tr>\n'
        )

    filas_destinos = ""
    for i, row in mejores.iterrows():
        bg = "#f0f7ff" if i % 2 == 0 else "#ffffff"
        filas_destinos += (
            f'<tr style="background-color:{bg}">'
            f'<td style="padding:8px 14px">Madrid &rarr; {row["destino"]}</td>'
            f'<td style="padding:8px 14px;text-align:right;font-weight:bold;color:#c0392b">{row["precio"]:.2f}&nbsp;&euro;</td>'
            f'</tr>\n'
        )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;background-color:#f4f6f9;font-family:'Segoe UI',Arial,sans-serif">
<table width="100%" cellpadding="0" cellspacing="0" bgcolor="#f4f6f9">
<tr><td align="center" style="padding:30px 10px">
<table width="640" cellpadding="0" cellspacing="0" bgcolor="#ffffff"
       style="border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.10)">

  <!-- CABECERA -->
  <tr>
    <td bgcolor="#1F4E78" style="padding:36px 40px 28px;background-color:#1F4E78">
      <p style="font-size:42px;margin:0 0 10px;line-height:1">&#128642;</p>
      <h1 style="color:#ffffff;font-size:26px;margin:0 0 8px;font-weight:700;letter-spacing:-0.3px">
        Informe Semanal de Trenes
      </h1>
      <p style="color:#a8d4f5;margin:0;font-size:15px">
        Madrid &rarr; Espa&ntilde;a &nbsp;&bull;&nbsp;
        S&aacute;bado {fecha.isoformat()} &nbsp;&bull;&nbsp; {mes_str} {fecha.year}
      </p>
    </td>
  </tr>

  <!-- TARJETAS DE ESTADÍSTICAS -->
  <tr>
    <td style="padding:30px 40px 16px">
      <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
          <td width="33%" style="padding:0 5px 0 0">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td bgcolor="#eaf4fb"
                    style="background-color:#eaf4fb;border-radius:10px;padding:20px 12px;text-align:center">
                  <div style="font-size:34px;font-weight:800;color:#1F4E78;line-height:1">{n_ofertas}</div>
                  <div style="font-size:11px;color:#7f8c8d;margin-top:6px;text-transform:uppercase;letter-spacing:0.8px">
                    Ofertas encontradas
                  </div>
                </td>
              </tr>
            </table>
          </td>
          <td width="33%" style="padding:0 5px">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td bgcolor="#eaf4fb"
                    style="background-color:#eaf4fb;border-radius:10px;padding:20px 12px;text-align:center">
                  <div style="font-size:26px;font-weight:800;color:#1F4E78;line-height:1">
                    {precio_medio:.2f}&nbsp;&euro;
                  </div>
                  <div style="font-size:11px;color:#7f8c8d;margin-top:6px;text-transform:uppercase;letter-spacing:0.8px">
                    Precio medio
                  </div>
                </td>
              </tr>
            </table>
          </td>
          <td width="33%" style="padding:0 0 0 5px">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td bgcolor="#eaf4fb"
                    style="background-color:#eaf4fb;border-radius:10px;padding:20px 12px;text-align:center">
                  <div style="font-size:22px;font-weight:800;color:#1F4E78;line-height:1">
                    {destino_mas_barato}
                  </div>
                  <div style="font-size:13px;color:#c0392b;font-weight:700;margin-top:5px">
                    desde {precio_mas_barato:.2f}&nbsp;&euro;
                  </div>
                  <div style="font-size:11px;color:#7f8c8d;text-transform:uppercase;letter-spacing:0.8px">
                    Destino m&aacute;s barato
                  </div>
                </td>
              </tr>
            </table>
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- TOP 10 OFERTAS -->
  <tr>
    <td style="padding:16px 40px 16px">
      <h2 style="color:#1F4E78;font-size:17px;font-weight:700;margin:0 0 14px;
                 padding-bottom:8px;border-bottom:2px solid #eaf4fb">
        &#127942; Top 10 Mejores Ofertas de la Semana
      </h2>
      <table width="100%" cellpadding="0" cellspacing="0"
             style="border-radius:8px;overflow:hidden;border:1px solid #d6e8f5;font-size:13px">
        <tr bgcolor="#1F4E78">
          <th style="padding:10px 12px;color:#fff;text-align:left;font-weight:600">#</th>
          <th style="padding:10px 12px;color:#fff;text-align:left;font-weight:600">Ruta</th>
          <th style="padding:10px 12px;color:#fff;text-align:center;font-weight:600">Horario</th>
          <th style="padding:10px 12px;color:#fff;text-align:center;font-weight:600">Duraci&oacute;n</th>
          <th style="padding:10px 12px;color:#fff;text-align:center;font-weight:600">Operador</th>
          <th style="padding:10px 12px;color:#fff;text-align:center;font-weight:600">Tipo</th>
          <th style="padding:10px 12px;color:#fff;text-align:right;font-weight:600">Precio</th>
        </tr>
        {filas_ranking}
      </table>
    </td>
  </tr>

  <!-- PRECIO MÍNIMO POR DESTINO -->
  <tr>
    <td style="padding:8px 40px 34px">
      <h2 style="color:#1F4E78;font-size:17px;font-weight:700;margin:0 0 14px;
                 padding-bottom:8px;border-bottom:2px solid #eaf4fb">
        &#128205; Precio M&iacute;nimo por Destino
      </h2>
      <table width="52%" cellpadding="0" cellspacing="0"
             style="border-radius:8px;overflow:hidden;border:1px solid #d6e8f5;font-size:13px">
        <tr bgcolor="#1F4E78">
          <th style="padding:10px 14px;color:#fff;text-align:left;font-weight:600">Ruta</th>
          <th style="padding:10px 14px;color:#fff;text-align:right;font-weight:600">
            Precio m&iacute;nimo
          </th>
        </tr>
        {filas_destinos}
      </table>
    </td>
  </tr>

  <!-- PIE DE PÁGINA -->
  <tr>
    <td bgcolor="#1F4E78" style="padding:20px 40px;background-color:#1F4E78">
      <p style="color:#a8d4f5;font-size:11px;margin:0;text-align:center;line-height:1.7">
        Informe generado autom&aacute;ticamente &bull; Big Data Aplicado IA G2 &bull; {fecha.isoformat()}
        <br>Datos obtenidos de trenes.com. Precios sujetos a disponibilidad en el momento de la consulta.
      </p>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>"""


def enviar_informe(df: pd.DataFrame, fecha: date, ruta_excel: Path) -> None:
    html = _construir_html(df, fecha)
    mes_str = _MESES_ES[fecha.month]

    msg = MIMEMultipart("mixed")
    msg["Subject"] = (
        f"[Trenes] Informe semanal - {fecha.isoformat()} ({mes_str} {fecha.year})"
    )
    msg["From"] = _REMITENTE
    msg["To"] = _DESTINATARIO

    cuerpo = MIMEMultipart("alternative")
    texto_plano = (
        f"Informe semanal de trenes - {fecha.isoformat()}\n"
        f"Ofertas encontradas: {len(df)}\n"
        f"Precio medio: {df['precio'].mean():.2f} EUR\n"
        f"Destino mas barato: {df.groupby('destino')['precio'].min().idxmin()} "
        f"({df.groupby('destino')['precio'].min().min():.2f} EUR)\n"
        f"\nConsulta el Excel adjunto para el detalle completo."
    )
    cuerpo.attach(MIMEText(texto_plano, "plain", "utf-8"))
    cuerpo.attach(MIMEText(html, "html", "utf-8"))
    msg.attach(cuerpo)

    if ruta_excel.exists():
        with open(ruta_excel, "rb") as f:
            adjunto = MIMEBase(
                "application",
                "vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            adjunto.set_payload(f.read())
        encoders.encode_base64(adjunto)
        adjunto.add_header(
            "Content-Disposition",
            f'attachment; filename="{ruta_excel.name}"',
        )
        msg.attach(adjunto)

    print(f"Conectando con {_SMTP_HOST}:{_SMTP_PORT} (STARTTLS)...")
    with smtplib.SMTP(_SMTP_HOST, _SMTP_PORT) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(_REMITENTE, _APP_PASSWORD)
        smtp.sendmail(_REMITENTE, [_DESTINATARIO], msg.as_bytes())

    print(f"Informe enviado a {_DESTINATARIO}")
