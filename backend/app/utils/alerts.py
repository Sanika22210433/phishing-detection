"""
Email alert sender for phishing detections.
Uses Python's smtplib with TLS.
"""

import smtplib
import logging
from email.mime.text        import MIMEText
from email.mime.multipart   import MIMEMultipart
from flask                  import current_app

logger = logging.getLogger(__name__)


def send_phishing_alert(
    recipient:   str,
    input_data:  str,
    input_type:  str,
    confidence:  float,
) -> None:
    """
    Send a phishing-detected email alert to the user.

    Parameters
    ----------
    recipient   Destination email address.
    input_data  The flagged URL / email / message.
    input_type  "url" | "email" | "message"
    confidence  Model confidence score (0–1).
    """
    cfg       = current_app.config
    server    = cfg["MAIL_SERVER"]
    port      = cfg["MAIL_PORT"]
    username  = cfg["MAIL_USERNAME"]
    password  = cfg["MAIL_PASSWORD"]
    sender    = cfg["MAIL_DEFAULT_SENDER"]

    if not username or not password:
        logger.warning("SMTP credentials not configured — skipping alert email")
        return

    subject   = "⚠️ PhishGuard Alert: Phishing Detected"
    truncated = input_data[:200] + ("…" if len(input_data) > 200 else "")

    html_body = f"""
    <html><body style="font-family:sans-serif;color:#1a1a2e;padding:20px;">
      <h2 style="color:#e63946;">⚠️ Phishing Detected</h2>
      <p>A phishing attempt was detected in a <strong>{input_type}</strong> you submitted to PhishGuard.</p>
      <table style="border-collapse:collapse;width:100%;margin-top:16px;">
        <tr style="background:#f1f3f5;">
          <td style="padding:8px 12px;font-weight:bold;">Type</td>
          <td style="padding:8px 12px;">{input_type.capitalize()}</td>
        </tr>
        <tr>
          <td style="padding:8px 12px;font-weight:bold;">Input (truncated)</td>
          <td style="padding:8px 12px;word-break:break-all;">{truncated}</td>
        </tr>
        <tr style="background:#f1f3f5;">
          <td style="padding:8px 12px;font-weight:bold;">Confidence</td>
          <td style="padding:8px 12px;">{confidence*100:.1f}%</td>
        </tr>
      </table>
      <p style="margin-top:20px;color:#666;">
        Do not visit suspicious URLs or provide credentials to unknown sites.<br>
        Review the full details in your PhishGuard dashboard.
      </p>
      <hr style="border:none;border-top:1px solid #eee;margin:24px 0;">
      <p style="font-size:12px;color:#999;">
        This alert was generated automatically by PhishGuard.
      </p>
    </body></html>
    """

    msg                    = MIMEMultipart("alternative")
    msg["Subject"]         = subject
    msg["From"]            = sender
    msg["To"]              = recipient
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(server, port) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(username, password)
        smtp.sendmail(sender, recipient, msg.as_string())

    logger.info("Phishing alert email sent to %s", recipient)
