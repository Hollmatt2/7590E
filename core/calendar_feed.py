"""The renewal calendar feed: every accepted auto-renewal's last day to give notice, as an iCalendar file that
Outlook (or any calendar app) subscribes to and checks for changes.

Outlook fetches the address from Microsoft's servers, which cannot log in, so the address itself carries a secret
(User.calendar_token). Each event holds only the vendor, the business unit, the dates and a link to the agreement
page, which still needs a login. No contract text and nothing a reviewer wrote goes into the feed.

The deadlines come from the SQL view v_renewal_deadlines (migration 0018), not from Python.
"""
from datetime import date, timedelta, timezone

from django.db import connection

PRODUCT = "-//Calder Industrial Supply//Vendor agreement review//EN"
REMIND_DAYS = 14  # calendar apps that honour reminders on subscribed calendars warn this many days ahead


def renewal_deadlines():
    """Rows of v_renewal_deadlines, soonest first, with real dates (SQLite hands them back as text)."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT finding_id, agreement_id, vendor, business_unit, contract_end, notice_days, notice_deadline "
            "FROM v_renewal_deadlines ORDER BY notice_deadline, finding_id")
        columns = [column[0] for column in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    for row in rows:
        for key in ("contract_end", "notice_deadline"):
            if isinstance(row[key], str):
                row[key] = date.fromisoformat(row[key])
    return rows


def escape(text):
    """An iCalendar TEXT value: backslash, semicolon, comma and line breaks are escaped (RFC 5545, 3.3.11)."""
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def fold(line):
    """Fold a content line so no physical line is longer than 75 bytes (RFC 5545, 3.1)."""
    if len(line.encode("utf-8")) <= 75:
        return line
    parts, current, size, limit = [], "", 0, 75
    for character in line:
        width = len(character.encode("utf-8"))
        if size + width > limit:
            parts.append(current)
            current, size, limit = "", 0, 74  # a continuation line starts with a space, which counts
        current += character
        size += width
    parts.append(current)
    return "\r\n ".join(parts)


def spelled(day):
    return f"{day:%B} {day.day}, {day.year}"


def calendar(rows, link_for, host, stamp):
    """The iCalendar text for `rows`. `link_for(agreement_id)` gives the agreement page's full address."""
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODUCT}", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "X-WR-CALNAME:Calder renewal notice deadlines",
        "X-WR-CALDESC:" + escape("The last day to give notice on each vendor agreement that renews by itself."),
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H",
    ]
    for row in rows:
        deadline, link = row["notice_deadline"], link_for(row["agreement_id"])
        about = (f"{row['vendor']} ({row['business_unit']}): the agreement ends on {spelled(row['contract_end'])} "
                 f"and renews by itself unless Calder gives notice at least {row['notice_days']} days before. "
                 f"Agreement page (login needed): {link}")
        lines += [
            "BEGIN:VEVENT",
            f"UID:renewal-{row['finding_id']}@{host}",
            f"DTSTAMP:{stamp.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}",
            f"DTSTART;VALUE=DATE:{deadline:%Y%m%d}",
            f"DTEND;VALUE=DATE:{deadline + timedelta(days=1):%Y%m%d}",
            "SUMMARY:" + escape(f"Last day to give notice: {row['vendor']}"),
            "DESCRIPTION:" + escape(about),
            f"URL:{link}",
            "TRANSP:TRANSPARENT",
            "BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-P{REMIND_DAYS}D",
            "DESCRIPTION:" + escape(f"Notice to {row['vendor']} is due in {REMIND_DAYS} days"), "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "".join(fold(line) + "\r\n" for line in lines)
