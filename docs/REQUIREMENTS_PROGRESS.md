# RepairHub - requirements progress

Checked by automated tests (`tests/test_auth_flow.py`, 44 checks) unless marked "code review".
The full handout was not in the upload, so items marked (?) need you to confirm against it.

## Fixed settings (teacher's seed list)
| Requirement | Status |
|---|---|
| Username 6-20 chars | Done (register validation + DB column) |
| Password min 8 | Done (max 64 kept from your code) |
| Name fields max 50 | Done |
| "Forgot Password?" after 2 failed log-ins | Done - tested |
| Lockout 15 s / 30 s / 60 s (3, 6, 9 failures) | Done - tested |
| OTP expires in 5 minutes | Done - tested |
| Idle timeout 15 minutes | Done - tested (now redirects with a message and is logged) |
| IP block at 10 failures in 10 minutes | Done - tested |
| 3 different security questions from the bank | Done (code review) |

## Other features
| Feature | Status |
|---|---|
| Registration + email OTP, CAPTCHA, honeypot, CSRF | Done (code review) |
| Passwords / answers hashed with Argon2 | Done |
| Serial numbers encrypted (AES-GCM) | Done |
| Login OTP + resend cooldown | Done - tested |
| Forgot password: question -> OTP -> new password, history of 3 | Done (code review) |
| Activity log (append-only) + admin security dashboard | Done |
| Monitoring script -> security_flags | NEW: scripts/monitor.py - tested; thresholds are my assumptions (?) |
| Remember me 7 days (skips the email code; logout keeps the device trusted, "Forget this device" removes it) | UPDATED |
| Repair appointments (customer books, admin accepts / declines / proposes another date) | NEW |
| Admin > Settings (all limits editable, defaults in `app/settings.py`) | NEW |
| Registration no longer asks for device info (asked on the appointment form) | CHANGED |
| Customer dashboard + session heartbeat | NEW (was missing; template pointed at a route that did not exist) |
| Themed UI on all pages | NEW (admin dashboard keeps its old look) |
| Repair request submit/track pages | NOT built - tables exist, no pages yet (?) |
| Lockout after tier 3 (more than 9 failures) | Stays at 60 s tier; confirm what the handout wants (?) |
