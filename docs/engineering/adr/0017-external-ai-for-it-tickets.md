# ADR 0017 — IT staff may ask an outside AI about a ticket, with masked text

- Status: accepted (2026-12-11)
- Related: ADR 0004 (provider policy), ADR 0013 (review), `ai-service/app/pii.py`,
  `ai-service/app/tickets.py`, `TicketService.askExternalAi`,
  `DocumentService.proposeItGuide`

## Context

"AI gợi ý xử lý" answers from the knowledge base only. When no document covers
an incident, the IT staff got a fixed checklist for the category. The LLMs the
platform already calls know a great deal of general troubleshooting, but a
ticket carries names, e-mail addresses, machine names, IP addresses and, now and
then, a password.

While preparing this, the automatic classification was found to send ticket text
to any configured provider, outside the policy of ADR 0004.

## Decision

1. **The knowledge base first.** The outside AI is a separate button. It is never
   called automatically, and it stands out only when the knowledge base found
   nothing.
2. **Mask, show, then send.** `pii.mask` replaces e-mail addresses, phone and ID
   numbers, IP addresses, company hosts and shares, and secrets. The handler sees
   the masked text, edits it and sends it. ai-service masks the edited text again,
   and the ticket's log keeps who asked, the model, and the text as it was sent.
3. **The provider policy applies.** Ticket text is `noi_bo`.
   `TICKET_EXTERNAL_AI=false` makes it `mat`: only a local model reads tickets,
   for this feature and for the classification.
4. **The answer is marked as unverified.** No citations, links removed, and a
   step that may lose data or disturb other people is marked "Cẩn thận". The AI
   never acts on the ticket.
5. **The solution comes back into the knowledge base.** From a resolved ticket
   the IT staff propose a guide (`HD-<ticket code>`, guidance, IT domain, IT
   staff only). An administrator reviews it like any upload (ADR 0013), and the
   next similar ticket is answered from the knowledge base.

## Consequences

- The masking is a set of patterns: a person's name in free text is not caught.
  That is why a person reads the text before it is sent.
- IT staff still cannot upload other documents.

## Alternatives considered

- Falling back to the outside AI automatically: simpler to use, but text would
  leave the company without anyone having read it, and general knowledge would
  be mistaken for company procedure.
- A web search tool for the model: more recent answers, but the pages found are
  untrusted input to the model (prompt injection), which this platform keeps out.
