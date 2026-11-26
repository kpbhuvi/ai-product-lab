"""Generates the fictional "Lumen Workspace" knowledge base used to demo the RAG tool.

Run from the ai_lab folder:  python scripts/generate_sample_docs.py
Needs python-docx and reportlab (dev-only; not in requirements.txt).
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "sample_docs"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- 1. Markdown
(OUT / "refund_and_billing_policy.md").write_text("""# Lumen Workspace - Refund & Billing Policy

Last updated: January 2026

## Plans and pricing
Lumen Workspace is billed per user. Starter costs $12 per user per month, Business costs $24 per user per month, and Enterprise is custom-priced. Paying annually saves 20% compared with monthly billing. Universities, students and registered nonprofits receive a 30% education and nonprofit discount after verification by the support team.

## Refunds for monthly plans
Monthly subscriptions can be refunded in full within 7 days of the first charge. After that, monthly charges are non-refundable, but you can cancel at any time and keep access until the end of the paid month.

## Refunds for annual plans
Annual subscriptions are eligible for a full refund within 30 days of purchase. After 30 days, annual plans are not refunded in cash. The only exception is a documented service outage that breaches the uptime SLA described in the Customer Support Handbook. In that case Lumen issues an account credit for the affected months instead of a cash refund.

## How refunds are paid
Approved refunds are returned to the original payment method within 5 to 7 business days. Bank processing may add a few more days. Refunds are never paid to a different card or account.

## Changing the number of seats
Adding seats takes effect immediately and is charged pro rata for the rest of the billing period. Removing seats takes effect at the next renewal date. There is no refund or credit for seats removed mid-cycle.

## Failed payments
If a payment fails, Lumen retries the card three times: on day 1, day 4 and day 10 after the first failure. If all retries fail, the workspace becomes read-only for 14 days. After those 14 days the workspace is archived, and archived data is kept for 30 days before deletion. Admins receive an email after every failed attempt.

## Invoices and taxes
Enterprise customers with more than 50 seats can pay by invoice with net-30 terms. VAT or GST numbers can be added under Billing > Company details and apply to future invoices only. Past invoices cannot be reissued with a new tax ID.
""", encoding="utf-8")

# ------------------------------------------------------------------ 2. Plain text
(OUT / "release_notes_v3.2.txt").write_text("""LUMEN WORKSPACE - RELEASE NOTES
Version 3.2 - Released March 12, 2026

HIGHLIGHTS
1. Smart Search (Business and Enterprise plans). Search now understands meaning, not just keywords. Searching "budget approval" also finds a task titled "Get finance sign-off". Smart Search covers tasks, docs and comments and respects each person's permissions.
2. Offline mode for iOS and Android. You can view and edit assigned tasks without a connection; changes sync when you reconnect.
3. Bulk edit. Select up to 500 tasks at once to change assignee, status, labels or due date.
4. SCIM provisioning for Okta and Microsoft Entra ID (formerly Azure AD), so IT teams can create and deactivate users automatically. Enterprise plan only.

IMPROVEMENTS
- Dashboards load about 40% faster on workspaces with more than 10,000 tasks.
- CSV exports now use the workspace timezone instead of UTC.
- Comment threads can be collapsed.

BUG FIXES
- Fixed a login loop on Safari 17 when third-party cookies were blocked.
- Fixed duplicated notifications when a task was assigned and commented on within the same minute.
- Fixed an issue where archived projects still appeared in the sidebar search.

DEPRECATIONS
- The legacy REST API v1 will stop working on September 30, 2026. Migrate to API v2; the migration guide is in the developer portal.
- Webhook signatures now use the header X-Lumen-Signature-256. The old X-Lumen-Signature header is still sent until September 30, 2026.

KNOWN ISSUES
- Offline mode does not sync attachments larger than 25 MB. Those files upload once the device is back online and on Wi-Fi.
- Smart Search results can take up to 10 minutes to reflect brand-new tasks.
""", encoding="utf-8")

# ---------------------------------------------------------------------- 3. HTML
(OUT / "security_and_data_retention.html").write_text("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Lumen Workspace - Security, Privacy &amp; Data Retention</title>
<style>body { font-family: sans-serif; } h2 { color: #333; }</style>
<script>var analytics = {track: "page_view", note: "this script text must not be indexed"};</script>
</head>
<body>
<h1>Security, Privacy &amp; Data Retention</h1>
<p>Last reviewed: February 2026. This page describes how Lumen Workspace protects customer data.</p>

<h2>Certifications</h2>
<p>Lumen Workspace holds a SOC 2 Type II report, audited every year, and is certified to ISO 27001.</p>

<h2>Encryption</h2>
<p>Data is encrypted at rest with AES-256 and in transit with TLS 1.3.</p>

<h2>Data residency</h2>
<p>When a workspace is created, the owner can choose to store its data in the US region or the EU region. The region cannot be changed later without a migration request to support.</p>

<h2>Access control</h2>
<ul>
  <li>Multi-factor authentication is mandatory for all workspace admins and optional for members.</li>
  <li>Single sign-on through SAML 2.0 is available on the Business and Enterprise plans.</li>
  <li>Sessions expire after 12 hours by default. Admins can lower this to 1 hour.</li>
</ul>

<h2>Backups and recovery</h2>
<p>Backups run every 6 hours and are retained for 35 days. The recovery point objective (RPO) is 6 hours and the recovery time objective (RTO) is 4 hours.</p>

<h2>Retention and deletion</h2>
<p>When a workspace is deleted, its data is purged within 30 days. Audit logs are kept for 24 months on the Enterprise plan and 12 months on the Business plan.</p>

<h2>AI features</h2>
<p>Customer content is never used to train AI models. Requests to AI providers use zero-retention endpoints, which means the providers do not store prompts or responses.</p>

<h2>Incident response</h2>
<p>If a breach affecting customer data is confirmed, affected customers are notified within 72 hours.</p>
</body>
</html>
""", encoding="utf-8")

# ----------------------------------------------------------------------- 4. DOCX
from docx import Document

doc = Document()
doc.add_heading("PRD - Smart Search", level=0)
doc.add_paragraph("Product: Lumen Workspace | Status: Approved | Date: November 2025")

def section(title, paragraphs=(), bullets=()):
    doc.add_heading(title, level=1)
    for p in paragraphs:
        doc.add_paragraph(p)
    for b in bullets:
        doc.add_paragraph(b, style="List Bullet")

section("1. Problem statement", [
    "Today 38% of searches return zero results because search only matches exact keywords. "
    "Users scroll through projects or ask teammates instead. Support tickets mentioning "
    "'can't find' rose 22% quarter over quarter."])
section("2. Goals", bullets=[
    "Reduce zero-result searches from 38% to under 15% within 90 days of general availability.",
    "Raise the search-to-click rate from 41% to 60%.",
    "Keep p95 search latency under 400 ms."])
section("3. Non-goals", bullets=[
    "Searching inside file attachments such as PDFs and images in v1.",
    "A conversational assistant.",
    "Natural-language filters such as 'my overdue tasks'."])
section("4. Target users", [
    "Project managers who look for past decisions and approvals buried in comments, and new team "
    "members who need to learn context quickly."])
section("5. Requirements", bullets=[
    "FR1: Semantic matching across tasks, docs and comments using text embeddings.",
    "FR2: Results must respect permissions. A user never sees content from projects they cannot access.",
    "FR3: Results are grouped by type (tasks, docs, comments) with the best match first.",
    "FR4: New content becomes searchable within 10 minutes of creation.",
    "FR5: Available on the Business and Enterprise plans only. Starter keeps keyword search."])
section("6. Success metrics", bullets=[
    "Primary metric: zero-result rate.",
    "Secondary metrics: search-to-click rate and weekly active searchers.",
    "Guardrails: p95 latency, cost per 1,000 searches below $0.40, and zero permission-leak incidents."])
section("7. Rollout plan", [
    "Internal dogfood in December 2025, a beta with 50 workspaces in January 2026, and general "
    "availability in release 3.2 in March 2026."])
section("8. Risks and mitigations", bullets=[
    "Permission leakage through the vector index. Mitigation: filter by project access list at query time.",
    "Embedding cost on very large workspaces. Mitigation: embed only new or changed content incrementally.",
    "Weak results for one-word queries. Mitigation: hybrid ranking that blends keyword and semantic scores."])
section("9. Open questions", bullets=[
    "Should the Starter plan get a limited number of semantic searches per month?",
    "Should we use a hosted embedding API or a self-hosted model?"])
doc.save(OUT / "PRD_Smart_Search.docx")

# ------------------------------------------------------------------------ 5. PDF
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

styles = getSampleStyleSheet()
story = [Paragraph("Lumen Workspace - Customer Support Handbook (Internal)", styles["Title"])]

def pdf_section(title, items):
    story.append(Spacer(1, 10))
    story.append(Paragraph(title, styles["Heading2"]))
    for text in items:
        story.append(Paragraph(text, styles["BodyText"]))
        story.append(Spacer(1, 4))

pdf_section("1. Support channels by plan", [
    "Starter: email only, with a reply within 2 business days.",
    "Business: email and live chat, 8am to 8pm Eastern, Monday to Friday.",
    "Enterprise: 24x7 phone and chat, plus a named Technical Account Manager."])
pdf_section("2. Priority levels and first-response targets", [
    "P1 Critical (workspace unavailable or data loss): first response within 30 minutes, 24x7 for "
    "Enterprise. Business customers get a response within 2 hours during chat hours.",
    "P2 High (major feature broken but a workaround exists): 4 business hours.",
    "P3 Normal (something is not working as expected): 1 business day.",
    "P4 Low (questions and feature requests): 3 business days."])
pdf_section("3. Escalation path", [
    "Tier 1 support hands unresolved tickets to Tier 2 specialists, and Tier 2 escalates to the "
    "engineering on-call engineer. During a P1 incident the incident commander posts an update on "
    "the public status page every 30 minutes until service is restored."])
pdf_section("4. Uptime SLA and service credits", [
    "The monthly uptime commitment is 99.9% on the Business plan and 99.95% on the Enterprise plan.",
    "If uptime falls below the commitment but stays at or above 99.0%, the customer receives a "
    "credit of 10% of that month's fee. If uptime falls below 99.0%, the credit is 25%.",
    "Credits must be requested within 30 days and are applied to a future invoice. They are never "
    "paid out as cash."])
pdf_section("5. Account security requests", [
    "Password reset links expire after 30 minutes. Agents must never ask a customer for their password.",
    "Transferring workspace ownership requires written confirmation from the current owner, or from "
    "two admins if the owner is unreachable, followed by a 48-hour waiting period."])

SimpleDocTemplate(str(OUT / "customer_support_handbook.pdf"), pagesize=letter,
                  title="Customer Support Handbook").build(story)
print("Generated:", sorted(p.name for p in OUT.iterdir()))
