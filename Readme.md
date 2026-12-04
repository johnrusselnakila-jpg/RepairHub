

---

## Appointments, settings and remember-me (latest update)

**Appointments.** Customers book a repair from their dashboard (device, problem, preferred date and time).
Admins review them in *Appointments*: accept, decline, or propose another date when the shop is busy.
A proposed date becomes final only when the customer approves it (or the customer picks a different one).
Registration no longer asks for device information; it is entered on the appointment form.

**Settings.** Every rule (username/password limits, lockouts, IP blocking, idle timeout, code expiry and resend limits,
remember-me days, opening hours, capacity, closed days and holidays...) is editable in *Admin > Settings*.
Defaults live in one place: `SEED` in `app/settings.py`. To add a setting, add one entry there and read it with
`cfg.get("key")` (or `{{ cfg.key }}` in a template).

**Remember me.** Ticking the box skips the email code on that device for the configured number of days.
*Log out* ends the session only (the password is needed next time, the email code is not).
*Forget this device* on the dashboard removes the trust completely.

**Database.** The app upgrades older databases automatically on start (`app/db_upgrade.py`); the same SQL is in
`database/migration_v2.sql`. Check `logs/repairhub.log` if a feature seems to do nothing.
For the optional appointment serial number and emails, copy the new keys from `.env.example` into `.env`.

