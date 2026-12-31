---
name: catch-up
description: "Briefs the user when they come back to a long-running session: a short summary of what happened since their last message, then every decision still waiting for them, one at a time as a question dialog, with its screenshots sent right before the question and a recommended answer. Made for sessions that coordinate other sessions, where questions and pictures scroll away. Use when saying \"catch me up\", \"what did I miss\", \"I'm back\", \"what's waiting for me\", \"what do you need from me\", \"show me the decisions\", or \"/catch-up\"."
argument-hint: "[since, e.g. 14:30 | 2h | 2026-11-30] [topic]"
---

# /catch-up

User was away. Many messages came in meanwhile, and questions and pictures are far up in
the thread. Bring them up to date without any scrolling: what changed, then each decision
with everything needed to make it.

Two parts, in this order: a summary they can read in under a minute, then the decisions.

## 1. Find out what happened

Conversation may have been compacted, so don't trust memory alone:

```bash
python3 ~/.claude/skills/catch-up/history.py              # since the user's last message
python3 ~/.claude/skills/catch-up/history.py --since 14:30   # or 2h, or 2026-11-30
```

It prints, from this session's transcript: the user's own latest messages and dialog
answers, what you told them since, and every file you sent in the session with its path,
caption and whether it still exists. `/catch-up` itself doesn't count as a message. Pass on
a `since` from the user, and keep to a topic if they name one.

User's last message isn't always a decision, and they may have answered one question of
five. So the window is for the summary only. **Look for open decisions in the whole
session**, however old.

Then check what's still true before saying it: PR states, running sessions, the queue,
unread notifications. Read-only and quick. A question from two hours ago may have been
overtaken.

## 2. List the open decisions

Go through everything you asked, everything another session asked the user through you, and
everything waiting for them to look at or try. Drop what they answered, in any wording,
and what no longer matters. For each one left, note:

- what is asked, in plain words
- the choices, and which one you recommend and why
- what waits for it
- which pictures show it

Order: what blocks the most work first. Decide yourself what is yours to decide, and
mention it in the summary instead of asking.

## 3. Write the summary

One message, before the first dialog:

- **Done:** what is finished, as what the user can now see or do. Worst news first, if any.
- **In progress:** one line each, only what they'd wonder about.
- **Waiting for you:** the number of decisions, and one short line for each.

Lead with how long it covers ("Since 14:10"). About 15 lines at most. Leave out what they
already know, interim steps, message receipts, and names of sessions, unless they need one.
Links on PRs and issues.

## 4. Ask, one decision at a time

For each decision **with pictures**:

1. **Send its pictures now, even if you sent them before**: `SendUserFile` with
   `display: "render"`, `status: "normal"`, only the ones for this decision. At most four:
   the ones that show the difference best. The caption says which is which, in the same
   words as the options in the dialog.
2. **Then call `AskUserQuestion`** with this one question. Separate calls, in that order,
   not in parallel, so the pictures sit right above the dialog.
3. Wait for the answer before sending the next pictures.

Decisions **without pictures** come after those with, up to four in one dialog.

The user may see only the dialog, so each question stands on its own:

- **Question:** name the thing in full and what it's for. No bare issue numbers, no "option
  B from earlier", no "as discussed". One or two sentences of background fit here.
- **Options:** recommended one first, label ends in "(Recommended)". Each description says
  what happens if they pick it, and the cost. The recommended one also says why.
- **"Not now"** as an option when waiting is reasonable. It stays open and comes back next
  time.
- `multiSelect` when several can be true at once.

If a picture is gone, get it again (its branch, the session that made it, a new
capture). Can't get it: say so in the question. Never ask how something looks without
showing it.

Something to try rather than look at: give the command in a message right before the
dialog, and offer "Haven't tried it yet".

If they answer with a question of their own, answer it, then ask again. If they dismiss the
dialog, stop asking and list what's left.

## 5. Act on the answers

Collect all answers first, so they aren't kept waiting between dialogs. Then carry them out
in the usual way: tell the sessions concerned, start, merge, record. An answer covers what
was asked and nothing more.

End with a short message: what you've set going because of their answers, and what's still
open. No repeat of the summary.

**Nothing to decide?** Say that in the first line of the summary, and stop after it.
