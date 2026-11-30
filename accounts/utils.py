from django.conf import settings
from django.core.mail import send_mail
from django.utils.html import escape


def send_password_reset_email(recipient_email: str, reset_link: str) -> None:
    subject = 'Reset your BuildLedger password'
    safe_link = escape(reset_link)

    plain_message = (
        f"Hi,\n\n"
        f"We received a request to reset your BuildLedger password.\n"
        f"Use the link below to set a new password (expires in 30 minutes):\n\n"
        f"{reset_link}\n\n"
        f"If you didn't request a password reset, you can safely ignore this email."
    )

    html_message = f"""\
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
</head>
<body style="margin:0; padding:0; background-color:#f4f6f8; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:40px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px; background:#ffffff; border-radius:10px; border:1px solid #e5e7eb; overflow:hidden;">
          
          <!-- Header -->
          <tr>
            <td style="background-color:#111827; padding:24px 32px;">
              <span style="color:#ffffff; font-size:20px; font-weight:700; letter-spacing:-0.3px;">
                BuildLedger
              </span>
            </td>
          </tr>

          <!-- Body -->
          <tr>
            <td style="padding:32px; color:#1f2937;">
              <h2 style="margin:0 0 12px; font-size:20px; font-weight:600; color:#111827;">
                Reset your password
              </h2>
              <p style="margin:0 0 24px; font-size:15px; line-height:1.6; color:#4b5563;">
                We received a request to reset the password for your BuildLedger account. Click the button below to choose a new password.
              </p>

              <!-- CTA Button -->
              <table role="presentation" cellspacing="0" cellpadding="0" style="margin:0 0 24px;">
                <tr>
                  <td style="border-radius:6px; background-color:#2563eb;">
                    <a href="{safe_link}" target="_blank"
                       style="display:inline-block; padding:12px 24px; font-size:15px; font-weight:600; color:#ffffff; text-decoration:none; border-radius:6px;">
                      Reset Password
                    </a>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 16px; font-size:13px; line-height:1.5; color:#6b7280;">
                This link will expire in <strong>30 minutes</strong>. If you didn’t request this, you can safely ignore this email—your password won’t change.
              </p>

              <!-- Fallback URL -->
              <div style="margin-top:24px; padding-top:16px; border-top:1px solid #e5e7eb;">
                <p style="margin:0 0 6px; font-size:12px; color:#6b7280;">
                  Button not working? Copy and paste this link into your browser:
                </p>
                <p style="margin:0; font-size:12px; line-height:1.4; word-break:break-all;">
                  <a href="{safe_link}" style="color:#2563eb; text-decoration:underline;">{safe_link}</a>
                </p>
              </div>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="background-color:#f9fafb; padding:16px 32px; border-top:1px solid #e5e7eb; text-align:center;">
              <p style="margin:0; font-size:12px; color:#9ca3af;">
                &copy; BuildLedger. Automated security notification.
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""

    from mail_service.service import send_email
    send_email(recipient_email, subject, plain_message)
