# Adapter: email (`email`)

Emails the run's at-a-glance summary to **the person's own address**, and to no one else. It's the simplest way to get a weekly ping on your phone.

## Config

```yaml
adapters:
  email:
    enabled: true
    method: gmail_draft     # gmail_draft | gmail_send | smtp
    to: "you@example.com"   # your own address
    subject_prefix: ""      # default "<city> Digest"; subject is "<prefix> — <run date>"
```

The subject format stays fixed, so you can build a mail filter or a VIP rule on it.

## Methods

### `gmail_draft` (default, safest)

Needs the **Gmail** connector in Claude. Each run creates a draft addressed to `to`. Nothing is sent: you get a draft to open (or ignore). Use this to try the adapter out.

### `gmail_send`

Same connector. It sends the message instead of drafting it. Only use this after `gmail_draft` looks right. For scheduled runs, allow only the connector's create-draft and/or send tool in `profiles/<name>/allowed-tools.txt`, never its search or read tools.

### `smtp` (no connector; any email provider)

Uses `tools/digest.py email`. Set these environment variables for whatever runs the digest (for scheduled runs, put them in `~/.city-digest.env` as `export NAME=value` lines; `scripts/run-digest.sh` loads that file if it exists):

```
DIGEST_SMTP_HOST=smtp.gmail.com       # your provider's SMTP server
DIGEST_SMTP_PORT=587
DIGEST_SMTP_USER=you@example.com
DIGEST_SMTP_PASSWORD=<an app password, not your normal password>
```

Gmail, iCloud, Fastmail and Outlook all support app passwords for this. Never put the password in `config.yaml` or any file in this folder.

Check it with `python3 tools/digest.py email <profile> <digest path> --dry-run`, which prints the message without sending.

## Per run

1. Body: the digest file's at-a-glance section, up to the "Details" heading, plus the "In season" paragraph if there is one. Then a line with the full digest's file path and, if the Notion adapter is on, the digest page link. Don't write new content: reuse what the run produced.
2. Recipient: exactly `to`. No BCC, and no other recipients unless they're listed under `cc_confirmed` (see Safety). If `to` is empty or isn't an email address, skip and note it.
3. Plain text: the Gmail connector's body field doesn't render Markdown, so strip `**`, backticks and `#` heading markers, and turn headings into short capitalized lines, before sending. (Tested 2026-10-03: the draft reads cleanly that way.)
4. `smtp`: run `python3 tools/digest.py email <profile> profiles/<name>/digests/<date>.md`. `gmail_*`: create the draft or send with the connector, using the same subject and body.

## Safety

- Never read, search or label the person's mailbox. This adapter only writes one message to the person themselves.
- If the person asks to add someone else (a partner, say), explain that it would send them a real email every run, and confirm. Then add a separate `cc_confirmed: [address]` list. Only the `gmail_*` methods honor it (the SMTP command always sends to `to` alone), and every run notes each extra recipient in Run notes.
