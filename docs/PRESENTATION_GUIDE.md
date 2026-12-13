# Legal-AI 2.0 — Simple Guide

**What it is:** a helper that answers questions about **Nigerian law** in plain, easy words.
You can **type or talk** to it in **English, Hausa, or Yorùbá**. It only uses **real laws**, it always
**shows where it found the answer**, and it says **"I'm not sure"** instead of guessing.

This guide explains, in simple words, **what each team built** and **how it all works together** — so anyone
can understand it and present their part.

---

## 1. The big idea (in one picture)

Think of it as a **very careful librarian** who knows the law:

1. You **ask a question** — by typing or by speaking.
2. It looks through a shelf of **real Nigerian law books** to find the right pages.
3. It **reads those pages** and explains them in **simple words**.
4. It **shows you which law and section** it used — so you can trust the answer.
5. If the answer **isn't in the books**, it **says so** instead of making something up.
6. It can also **translate** your question (Hausa / Yorùbá) and **read the answer out loud**.

```
   You ask  ─►  It finds the right law  ─►  It explains it simply  ─►  It shows the exact law + section
  (type or speak)     (searches its                (short, plain              (so you can check it)
                        law library)                 answer)
```

The most important rule: **it only talks about real law it can point to. No guessing.**

---

## 2. The teams, explained simply

Five teams each built one part. Put together, they make the whole helper.

### Team 1 — The Law Library
*They collected the real laws.*

- Gathered and cleaned about **30 Nigerian law documents** — the Constitution, and laws about arrest, work,
  marriage, tenants, consumers, and more.
- Made a **list of every law** the helper is allowed to use, with notes on **where each one came from**, so the
  helper only ever uses **trusted** laws.
- This round they **added 9 new law documents** (below) and **2 new topics**: **data protection** and **insurance**.

**The 9 new documents added:**

1. Constitution of Nigeria (Fifth Alteration) 2023 — Schedules
2. Labour Act (Cap L1) — Schedule
3. Employees' Compensation Act 2010 — Schedules
4. Marriage Act (Cap M6) — Schedules
5. Legal Aid Act 2011 — Schedules
6. Police Act 2020 — Schedules
7. Nigeria Data Protection Act 2023 — Schedule
8. NDP General Application and Implementation Directive 2025 — Schedules
9. Nigerian Insurance Industry Reform Act 2025 — Schedules

> The "allowed laws" list grew from **24 to 33** documents. The last three added the new **data protection** and
> **insurance** topics.

### Team 2 — The Brain (the main part)
*They built the part that finds answers and talks to you.*

- When you ask, it **finds the right law pages**, then a small AI **writes a simple answer using only those pages** —
  not from memory, so it can't make things up.
- It **double-checks** that the answer really matches the law, and **blocks unsafe things** (like promising "you
  will win your case").
- Every answer comes with **source cards** showing the exact **law and section**.
- Quick shortcuts: a **dictionary** of common legal words (like "bail") answers in about **one second**.
- They also built the **screen you see and use** — the chat.

### Team 3 — The Translator
*They make it work in Nigerian languages.*

- Uses a **Nigerian AI called N-ATLaS** to translate.
- The clever trick: it **translates your question into English**, lets the Brain find the answer the normal way,
  then **translates the answer back** into your language. That way all the safety checks still work.
- Works well in **Hausa**; **Yorùbá** is okay but weaker; **Igbo** isn't reliable yet.

### Team 4 — The Voice
*They let you talk to it and hear it talk back.*

- **Listening:** you can **speak** your question and it turns your voice into words.
- **Speaking:** press **"Listen"** and it **reads the answer out loud** (Hausa, Yorùbá, English).

### Team 5 — The Testers
*They check how good it is.*

- Gave the helper a **test of 31 questions** and counted how often it did the right thing.
- Results: it answered correctly **about 7 out of 10 times**, and when it needed to name a law, it picked the
  **right one about 9 out of 10 times**. It also knows when to say **"I'm not sure."**

---

## 3. How we put it on the internet

Some parts are **small** and run on a **laptop**. The translator and the voice are **big** and need a **powerful
computer with a special chip (a GPU)** — so those run on a **rented cloud computer**, and the laptop talks to them
over the internet.

```
   LAPTOP (small parts)                 CLOUD COMPUTER with a GPU (big parts)
   ┌───────────────────────┐  internet  ┌──────────────────────────────────┐
   │  the screen (chat)     │ ─────────► │  the Translator (N-ATLaS)        │
   │  the English Brain     │ ◄───────── │  the Listening (speech → words)  │
   │  the law library       │            │  the Speaking (words → voice)    │
   └───────────────────────┘            └──────────────────────────────────┘
```

- The English part works **on its own**, even with no internet.
- The Nigerian-language and voice parts need the **cloud computer** switched on.
- Each extra feature has an **on/off switch**, so if the cloud computer is off, the English part still works fine.

> **Note (honest):** right now the cloud link is a **temporary one** — good for showing the demo, but it would need
> a more permanent setup before real people use it every day.

---

## 4. What works now, and what's still coming

| Part | How it's going |
|---|---|
| Answering English law questions (with sources) | ✅ Working — this is the live demo |
| Saying "I'm not sure" instead of guessing | ✅ Working |
| The law library (now with data protection + insurance) | ✅ Working |
| Answering in Hausa / Yorùbá (text) | ✅ Working (needs the cloud computer on) |
| Guessing your language automatically (typing) | ✅ Working |
| Listening to your voice | ✅ Working |
| Reading answers out loud (Hausa / Yorùbá / English) | 🟡 Built, waiting for the cloud computer |
| Igbo translation and voice | ⚠️ Not reliable yet |
| A permanent, real-world setup | ❌ Not ready — this is a demo |

---

## 5. How to show it (a 5-minute demo)

1. **Ask an English question** — *"What must police tell me when they arrest me?"* → show the answer and the
   **source card** (the real law it used).
2. **Show it being careful** — ask something silly (*"best jollof recipe?"*) → it politely says no. Ask a legal
   topic it doesn't have → it says *"I couldn't find this in the law."*
3. **Quick word answer** — type *"what does bail mean?"* → it answers in about a second.
4. **Nigerian language** — pick **Hausa**, ask a Hausa question → it answers **in Hausa**, with the English sources.
5. **Voice** (if the cloud computer is on) — **speak** a question, then press **Listen** to hear the answer.
6. **The charts page** — show simple usage charts. (It never saves what people typed — privacy by design.)

---

## 6. What it still can't do — and why (being honest)

Each limit comes with the reason behind it:

- **Answers can be slow (up to about 2 minutes), and it's sometimes too careful.**
  *Why:* the "brain" is a **small AI running on a laptop**, not a big cloud one — so it thinks slowly, and its
  safety rules are strict, so now and then it says *"I'm not sure"* when it could have answered.

- **Yorùbá is weaker than Hausa, and Igbo isn't reliable yet.**
  *Why:* the Nigerian translation AI (**N-ATLaS**) learned from **much more Hausa** than Yorùbá or Igbo, and there
  isn't a good open **Igbo voice** model yet.

- **The Nigerian-language and voice parts only work when the cloud computer is on.**
  *Why:* those models are **too big to run on a laptop**, so they live on a **rented cloud computer**. If it's
  switched off, those features pause — but the English part still works on its own.

- **The internet link to the cloud computer is temporary.**
  *Why:* we use a **free, temporary link** to reach it; its address changes and it stops when the cloud computer
  sleeps — fine for a demo, but it needs a permanent setup for real daily use.

- **We couldn't run every model at the same time.**
  *Why:* we had **one cloud computer with limited memory**, so some models didn't fit together — we had to pick a
  **lighter voice model** that shares the space.

- **The test scores are a rough snapshot, not a promise.**
  *Why:* the test used only **31 questions written by the team**, so it gives a general idea, not a guarantee.

- **The automatic test can't check whether the law is explained correctly.**
  *Why:* it only checks **behaviour** (did it show a source? did it refuse the right things?). Deciding whether the
  **law itself is right** needs a **real lawyer**.

- **This is a school/demo project, not a finished product.**
  *Why:* parts still need **checking the sources are genuine, a permanent setup, and legal review** before anyone
  should rely on it for real legal advice.

---

## 7. The teams at a glance

| Team | What they made |
|---|---|
| Team 1 — Law Library | Collected and cleaned the real Nigerian laws |
| Team 2 — The Brain | Finds answers from the law, checks them, and built the screen |
| Team 3 — Translator | Makes it work in Hausa and Yorùbá |
| Team 4 — Voice | Lets you talk to it and hear it talk back |
| Team 5 — Testers | Measured how well it works |

*Built using free, open tools and Nigerian AI models (N-ATLaS for translation, NCAIR for listening, and open
text-to-speech for the voice).*
