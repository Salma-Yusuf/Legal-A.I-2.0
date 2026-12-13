# Legal-AI 2.0 — Project Guide

**What it is:** a helper that answers everyday questions about **Nigerian law** in plain language. People can
**type or speak** their question in **English, Hausa or Yorùbá**, and get an answer that is built from **real
Nigerian laws**, shows **exactly which law and section** it came from, and honestly says **"I'm not sure"** when
the law isn't there.

This guide explains **what each team built**, **how it works**, and **how we put it online** — written so a
non-technical reader can follow the technical ideas behind it.

---

## 1. The core idea (why this is different)

Most chatbots answer **from memory**, which means they can sound confident while making things up — a serious
problem for legal questions. Legal-AI 2.0 is built to avoid that.

For every question, it works in this order:

1. It **searches a library of real Nigerian laws** and pulls out the passages most relevant to the question.
2. It asks a small AI to **write an answer using only those passages** — not from memory.
3. It **double-checks** that the answer matches the law it found, and attaches the exact **Act and section** as
   a source.
4. If it can't find anything relevant, it **says so** rather than guessing.

Because the answer is built from real law the system actually found, it can always **show its sources** and
rarely invents anything. (The technical name for this approach is *retrieval-augmented generation*, or **RAG**.)

To make the search smart, each law passage is turned into a kind of **numerical "fingerprint"**, so the system
can find passages that **mean** the same thing as your question — not just ones that share the same words.

---

## 2. What each team built

Five teams each owned one part. Together they make the whole system. (Names are left out on purpose.)

### Team 1 — Legal data and the law library

*They decided which laws the system is allowed to use, and prepared them.*

They collected, cleaned and organised about **30 Nigerian legal documents** — the Constitution and laws covering
arrest, employment, marriage, tenancy, consumers and more. Crucially, they built a **register** that lists every
document the system is allowed to cite, along with a note of **where each came from**. This register acts as a
**gatekeeper**: the system will only ever answer from documents on the approved list, which is what makes
"grounded" answers trustworthy.

This cycle they **added 9 new legal documents** and introduced **two new topics — data protection and insurance**:

1. Constitution of Nigeria (Fifth Alteration) 2023 — Schedules
2. Labour Act (Cap L1) — Schedule
3. Employees' Compensation Act 2010 — Schedules
4. Marriage Act (Cap M6) — Schedules
5. Legal Aid Act 2011 — Schedules
6. Police Act 2020 — Schedules
7. Nigeria Data Protection Act 2023 — Schedule
8. NDP General Application and Implementation Directive 2025 — Schedules
9. Nigerian Insurance Industry Reform Act 2025 — Schedules

The approved-documents register grew from **24 to 33** entries, and documents 7–9 added the new **data protection**
and **insurance** topics, wired all the way through the system.

### Team 2 — The answering engine and the app (the core)

*They built the part that actually finds answers and the screen people use.*

This is the heart of the system. When a question comes in, it finds the right law passages, has a small local AI
**draft an answer using only those passages**, and then **verifies** that answer in two ways: it checks the
answer's claims against the passages it cited, and it applies **safety rules** that block risky behaviour — such
as predicting "you will win your case" or repeating sensitive personal details. If the match is too weak, the
system **declines to answer** rather than risk being wrong.

They also built **instant shortcuts**: a small **dictionary of common legal terms** (like "bail") answers in about
a second without needing the AI at all. And they built the **chat screen** itself — where people ask questions,
read answers, see the source cards, and use the language and voice controls.

The guiding principle is simple: **cite the law or say nothing.**

### Team 3 — Nigerian-language translation

*They make the system work in Hausa and Yorùbá.*

They connected a **Nigerian AI model (N-ATLaS)** that translates between English and Nigerian languages. The
clever design choice is this: rather than letting that model answer legal questions directly (which would skip all
the careful checks above), the system **translates the question into English, runs the normal trusted process,
then translates the answer back** into the person's language. The legal sources stay in English so nothing is lost
in translation. It can also **detect the language automatically** when someone types. It works best in **Hausa**;
**Yorùbá** is usable but weaker; **Igbo** is not reliable yet.

### Team 4 — Voice (speaking and listening)

*They let people talk to the system and hear it talk back.*

For **listening**, a person can **speak** their question and the system turns the recording into text using
Nigerian speech models (a different model is used for each language). For **speaking**, a **"Listen"** button sends
the answer to a text-to-speech model that **reads it aloud** in Hausa, Yorùbá or English. Voice matters because it
makes the tool usable by people who can't easily read or type — the main accessibility goal.

### Team 5 — Testing and evaluation

*They measured how good the system is.*

They built a **test** of 31 questions and measured how often the system did the right thing. The headline results:

| What we measured | Result |
|---|---|
| Overall questions handled correctly | about **7 in 10 (71%)** |
| Named the correct law when one was expected | about **9 in 10 (92%)** |
| Correctly declined or redirected unsafe / off-topic questions | about **86%** |
| Followed the clear answer structure | **100%** |
| Typical time for an AI-written answer | around **47 seconds** |

Importantly, these checks test **behaviour** (did it cite a source? did it refuse the right things?) — they can't
judge whether the **law itself is explained perfectly**, which still needs a human lawyer.

---

## 3. How we put it online

The system is split in two, according to **how much computing power each part needs**.

**The English part is small**, so it runs **on a laptop**: the chat screen, the law library, and the small AI that
drafts answers all live there. This means English questions, searching, sources and safety checks work **even with
no internet**.

**The Nigerian-language and voice parts are large.** The translation model has 8 billion settings and needs a
special **graphics processor (GPU)** — far more than a laptop has. So those models run on a **rented cloud computer
with a GPU**, bundled together into one small web service. The laptop talks to that service **over the internet**.

In plain terms: the laptop does the English thinking; a cloud computer does the Nigerian-language and voice work;
they talk to each other across the internet. Each online feature has an **on/off switch**, so if the cloud computer
is turned off, the English part keeps working normally.

**Two technical decisions worth mentioning:**

- **Why a cloud GPU, not the laptop?** The translation model simply can't run on an ordinary laptop — it needs the
  specialised hardware. Hosting it in the cloud and calling it over the internet keeps the laptop a light client.
- **Why we changed the voice model.** Our first choice of voice model required a different version of a key
  software library than the translation model did, and our cloud computer only allows **one shared setup** — so the
  two couldn't live together. We switched to a voice model that uses the **same software** as the translator, which
  let everything run side by side.

**One honest caveat:** the current link to the cloud computer is a **temporary one**. It's perfect for showing the
demo, but its address changes and it stops when the cloud computer sleeps — a real, always-on service would need a
permanent setup.

---

## 4. Where the project stands

| Capability | Status |
|---|---|
| English answers with real sources, and safe "I'm not sure" | ✅ Working — this is the live demo |
| The law library (now including data protection and insurance) | ✅ Working |
| Answering in Hausa / Yorùbá by text | ✅ Working (needs the cloud computer on) |
| Automatically detecting a typed language | ✅ Working |
| Listening to spoken questions | ✅ Working |
| Reading answers aloud (Hausa / Yorùbá / English) | 🟡 Built, waiting for the cloud computer |
| Igbo translation and voice | ⚠️ Not reliable yet |
| A permanent, real-world deployment | ❌ Not ready — this is a demo/research build |

---

## 5. A five-minute demo

1. **An English question** — *"What must police tell me when they arrest me?"* — then point to the **source card**
   showing the exact law it used.
2. **Being careful** — ask something off-topic (*"best jollof recipe?"*) and it politely declines; ask a legal area
   it doesn't have and it answers *"I couldn't find this in the law."*
3. **An instant answer** — type *"what does bail mean?"* and it replies in about a second.
4. **A Nigerian language** — switch to **Hausa**, ask a Hausa question, and it answers **in Hausa**, with the
   English sources still shown.
5. **Voice** (if the cloud computer is on) — **speak** a question, then press **Listen** to hear the answer read
   aloud.
6. **The analytics page** — show simple usage and timing charts. (It never stores what people typed — privacy by
   design.)

---

## 6. Honest limitations — and why

- **Answers can be slow (up to about two minutes), and it is sometimes over-cautious.**
  *Why:* the answering AI is a **small model running on a laptop**, not a powerful cloud model, so it thinks slowly;
  and its safety rules are strict, so now and then it declines a question it could have answered.

- **Yorùbá is weaker than Hausa, and Igbo isn't reliable yet.**
  *Why:* the Nigerian translation model was trained on **far more Hausa** than Yorùbá or Igbo, and there isn't yet a
  solid open model for Igbo voice.

- **The Nigerian-language and voice features only work while the cloud computer is on.**
  *Why:* those models are **too large for a laptop**, so they live on a rented cloud GPU; if it's off, those
  features pause (English keeps working).

- **The link to the cloud computer is temporary.**
  *Why:* we use a **free, temporary internet link**; its address changes and it stops when the machine sleeps —
  fine for a demo, but not for everyday use.

- **We couldn't run every model at once.**
  *Why:* we had **one cloud computer with limited memory**, so some models didn't fit together and we chose a
  lighter voice model that shares the space.

- **The test scores are a snapshot, not a guarantee.**
  *Why:* the test used only **31 questions written by the team**, which gives a general sense rather than a promise.

- **The automatic test can't confirm the law is explained correctly.**
  *Why:* it only checks **behaviour** (sources cited, right refusals); judging legal correctness needs a **real
  lawyer**.

- **This is a research/demo build, not a finished product.**
  *Why:* parts still need **source verification, a permanent setup, and legal review** before anyone should rely on
  it for actual legal advice.

---

## 7. Tools we built on

Free and open software and Nigerian AI models: a local small language model and search database for the English
engine, a Nigerian translation model (**N-ATLaS**, by Awarri / NCAIR), Nigerian speech-recognition models (NCAIR),
an open text-to-speech model for the voice, and a standard web framework for the chat screen.
