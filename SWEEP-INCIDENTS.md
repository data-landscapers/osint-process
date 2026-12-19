<!-- reader: cc; type: runbook -->
# Sweep — incidents (procedure)

**Cyber incidents, and internet shutdowns and outages, in African countries.** It feeds two published Corpus datasets, *Cyber incidents* and *Internet shutdowns and outages* *(Bill, 2026-12-17)*; before it, their rows came only from what the other sweeps met in passing.

Run by `SWEEP-CYCLE.md` on its rotating day, held in `osint-logs/sweep-cycle_log.md`; standalone trigger "**run the incidents sweep**".

**`SWEEP-REGIONAL.md` applies whole except where this file differs**: §3 the Agent brief (`agent_run`, `effort: "medium"`), §3a **the Agent returns leads, never bodies**, §5 the firewall (drop log in `sweep/incidents/`), §6 the window. `sweep_batch: incidents-YYYY-MM-DD`.

## 1. Shape — three legs

| Leg | Loops over | Briefs |
|---|---|---|
| **A. Cyber incidents** | the five regions | 5 |
| **B. Shutdowns and outages** | the five regions | 5 |
| **C. Follow-up** | the open shutdown rows, in one brief | 1, plus the pages in §4 |

**The regions and the languages to search in**, named to the Agent with their countries (the `Region` column of `lookups/countries.csv`):

- XNA North Africa: Arabic, French, English
- XWA West Africa: English, French, Portuguese
- XCA Central Africa: French, English, Portuguese, Spanish
- XEA East Africa and the Horn: English, Arabic, Swahili, Somali
- XSA Southern Africa: English, Portuguese

## 2. The two region briefs

**Leg A, intent:** every cyber incident reported within the window that harmed the public, a government body or a business in `{region}`, and every official step on an earlier one.

- **Seek:** ransomware, data breaches and leaks, website defacement, denial of service, theft from banks and mobile money by intrusion, systems taken offline by attack; the victim's own notice; statements, fines, orders, arrests and court rulings about a named incident.
- **Not wanted:** threat reports and statistics with no named victim, vendor predictions, awareness campaigns, training, ordinary online fraud.
- **Topic head-start:** place = ISO-3; `infra.cybersec` first.

**Leg B, intent:** every loss of internet, phone, mobile money or social media service in `{region}` reported within the window, deliberate or not, and every report that an earlier one ended or continues.

- **Seek:** shutdowns around elections, protests, exams and conflict; blocks on social media or messaging; outages from cable or fibre damage, power, fuel, fire, equipment or attack; one operator or one town is enough; orders, regulators' statements, operators' notices, court cases and compensation.
- **Ask the Agent for** where, when it began and ended, the cause, who ordered it and which services. They help it find the right page; the page is the evidence.
- **Not wanted:** general complaints of poor coverage with no dated loss, planned maintenance nobody noticed, electricity cuts with no effect on networks, blocks on a single website.
- **Topic head-start:** place = ISO-3; `infra.connect` first, then `gov.discourse` or `infra.energy` where it fits.

**The origin screen applies** (`wiki/origin-screen.md`).

**An incident report is our subject**: never `off-topic` because it is short, local or only an operator's notice. A one-paragraph report that gives the place, the date and the service lost is a source, not a `headline-only-stub`.

## 3. Leg C — is it back?

The parent reads `C:\CORPUS\outputs\datasets\internet-shutdowns\internet-shutdowns.csv`, read-only, and passes the rows whose `status` is not `Ended` as literal lines: country, place, start date, services, cause.

**The brief:** for each line, any report that service returned, when, or that it is still off. **The window does not bind it**: a report of any date after the start is wanted, and an old one is logged with its own `published` date, never `out-of-window`. A line answered nil stays on the list for the next run.

## 4. Pages read directly

Leg C's sub-agent also opens these, newest entries first. **Each is a lead**: stage the entry's own page where it is a dated article or finding, and look for the press or official report behind it.

- `https://pulse.internetsociety.org/en/shutdowns/`: **it leaves ended blocks marked as ongoing**, so it never proves a cut continues
- `https://explorer.ooni.org/findings`
- `https://www.accessnow.org/campaign/keepiton/`

**Stage the page, never a tracker's database, a bulk export or its API**: their licences bar republishing (`C:\CORPUS\documentation\shutdown-data-sources.md`). A page that will not load is named in `notes=` and the leg carries on.

## 5. Delegation

Three sub-agents, one a leg, labelled **`incidents cyber`**, **`incidents shutdowns`** and **`incidents follow-up`**. The parent passes each its rows; **no sub-agent spawns another**. A leg that returns `context` is re-spawned on its remaining regions.

**A slice handed more than one leg runs them all, region by region**: the briefs are `agent_run` calls, not spawns, so a slice needs no sub-agent for them. **Never fold the five regions into one all-Africa brief**: the region names the languages, and the languages find the local reports. A slice short of context returns `remaining=` the regions and legs it has not run *(2026-12-18: the first run got one slice, ran legs A and B as one brief each and left leg C to a second slice)*.

**An item both legs meet** (a cyberattack that takes a network down) is staged once, by whichever writes first, and carries both `infra.cybersec` and `infra.connect`.

## 6. Finishing

1. **Stage-only, never `update wiki`**: the caller drains `new/`. Corpus's nightly dataset step (`DATASET-UPDATE.md`) reads what ingest admits; this sweep writes no dataset row.
2. One line for the whole sweep to `C:\CORPUS\corpus-manage\osint-log.md`:

```
YYYY-MM-DD hh:mm — incidents sweep, window <start>→<end>, took <Nm>; staged cyber/shut/follow = N/N/N, dropped N.
```

3. A region nil on the same leg three runs running, or an Agent error, is named on that line.
4. End on the standing status line (`STATUS.md`).

## 7. Cadence

11 `agent_run` calls a run, every second night. The test of its worth is rows, not files: if a month of it adds nothing to either dataset that another sweep had not staged, retire it.
