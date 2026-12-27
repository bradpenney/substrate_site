---
title: "Multiple AI CLIs, One tmux Session"
---

Substrate. Dev Tools, Living in the Terminal. Multiple AI CLIs, One tmux Session.

[pause 1]

An AI command-line tool asked to explain a stack trace mid-incident usually returns a confident, specific, plausible root cause, and a single model's answer is still one opinion. Getting a second opinion used to mean paging a colleague; with two AI CLIs in adjacent tmux panes, it takes as long as switching panes.

This page applies tmux panes to that cross-check: installing a CLI, the isolation that makes a second model useful, the pane setup, what an agent in a terminal can reach and how to limit it, the three-step cross-examination, and when it's worth the time. Tool details were checked against each vendor's documentation in December 2026; AI CLIs change quickly, so confirm against current docs.

## Installation.

At least one AI CLI is needed; the technique works with any combination.

There are two to cover here: Claude Code and Other AI CLIs.

First: Claude Code.

On Linux, Anthropic publishes signed apt and dnf repositories; the setup guide gives the repository steps, including how to verify the signing key. Prefer a signed package over piping an install script into a shell.

Second: Other AI CLIs.

Codex CLI (OpenAI) and Gemini CLI (Google) are each installed from their vendor's documentation. Package names and flags change faster than any article can track, so use the current command from those docs rather than one copied from here.

## The Core Idea: Panes as Independent Reviewers.

The setup is ordinary pane mechanics pointed at a new use: instead of one pane running htop and another tailing logs, each pane runs its own model, and you carry information between them by hand.

In the figure: Cross-checking with two AI command-line tools in tmux panes. 1, you describe the problem to Model A in pane 1; 2, it returns a proposed diagnosis; 3, you paste that answer into pane 2 and ask Model B what it thinks; 4, Model B agrees, disagrees, or adds a gap. Where the models disagree is where to look first.

Each pane is a separate process with its own context, so Model B sees nothing you said to Model A unless you paste it in. That way the second model comes to the first one's answer without having been talked into it.

## Setting Up the Panes.

The split takes two commands:

Tmux new dash S incident. Start a fresh session for this incident, like any other tmux workflow.

Tmux split-window dash H. Run inside the session: split side by side (left and right panes). Start the first AI CLI in the left pane and the second in the right.

For a third pane, such as a shell for checking the models' claims, run tmux split-window dash V from one of the two: it splits that pane top and bottom.

## What an Agent in a Terminal Can Reach.

An AI CLI isn't a chat window: it runs as your user, in your shell, so by default it can read anything you can read and, once approved, run commands with your permissions. Three habits keep that safe:

Keep production credentials out of reach. An agent can read home slash dot kube slash config, home slash dot aws slash credentials, dot env files and shell history, and send what it reads to the vendor's servers. Run AI CLIs from a workstation or session without production credentials loaded, never on a production host, and never with a break-glass role active.

Use the tool's permission controls, not trust. Claude Code, for example, asks before shell commands and edits in its default mode, offers a read-only plan mode for investigation, and can sandbox shell commands to restrict file and network access; its permission rules can deny specific commands outright. Avoid modes that skip prompts (bypass Permissions) anywhere near real infrastructure.

Check what you're allowed to share. Logs, stack traces and configuration often contain customer data, internal hostnames and secrets. Pasting them into a third-party model is a data transfer: follow the organization's policy on approved AI tools, and redact before pasting.

No agent gets write access to anything that matters (see Key Takeaways) is enforced by these controls plus the normal ones: changes reach production through Git and review, and the credentials that could change production directly aren't in the agent's environment.

## The Cross-Examination Move.

With both panes running, the technique itself is three moves, in order:

There are three to cover here.

First: Ask the First Question.

In pane 1, describe the problem and let the model propose a diagnosis or a fix. Make it concrete: here's a stack trace from the checkout service, what's the likely cause? rather than what's wrong with this. Treat the answer as a draft, not a verdict, as with any single AI answer.

Next: Move the Answer, Not Just the Question.

Switch panes (Prefix plus Arrow Key), and paste pane 1's actual answer into pane 2, not a paraphrase of it. Ask something specific: Here's another model's diagnosis of this stack trace. What's missing, or what would you check before trusting it?

Pasting the real answer matters. A vague what do you think about X bug gets a generic response; a concrete claim to react to gets a concrete critique.

Last: Weigh the Disagreement, Don't Just Average It.

Agreement is mild evidence, not proof: models trained on similar data share blind spots. Disagreement is the useful signal, because it marks where the problem statement or the evidence is ambiguous.

## When to Bother.

Cross-examining every question doubles your round-trip time for no reason. Reserve it for the moments where being wrong is expensive:

These are worth cross-examining. A fix about to touch production. An architectural call you can't easily undo. A root-cause theory you're about to act on.

And these you can skip. A syntax or flag question. Something you can verify yourself in seconds. A question with only one reasonable answer.

Judging that line takes practice: early on, expect to cross-examine things that didn't need it and skip something that did.

## Verification.

There's no command to run here. The check is whether the second opinion changed what you were about to do or confirmed it, and either is a fine outcome. A confirmation is still worth having before a risky change; a disagreement caught before you shipped a fix is worth far more than the thirty seconds it cost.

## Troubleshooting.

Two friction points come up almost immediately:

Copying between panes is clunky. Enable mouse mode (set dash G mouse on in home slash dot tmux dot conf) so click-drag selects text within one pane; in most terminals, hold Shift while dragging to use the terminal's own selection instead. Without the mouse, use tmux copy mode: Prefix plus open bracket, then move and select. With set dash G mode-keys vi in the config, those are the hjkl keys from Vim Survival Mode, Space to start a selection, and Enter to copy; Prefix plus close bracket pastes.

It feels expensive on every question. It is; see When to Bother and reserve it for consequential decisions.

## Key Takeaways.

Here are seven concepts and, for each one, what it means.

Panes as isolation: Each AI CLI pane has its own context; nothing crosses between them unless you paste it.

Paste the answer, not a summary: A second model needs the first one's actual claim to give a useful critique.

Disagreement is signal: Two models disagreeing points at real ambiguity, not a tie to break by guessing.

Save it for real stakes: Cross-examine before a risky fix or an unfixable decision; skip it for anything you can verify yourself in seconds.

Agents run as you: Keep production credentials out of the agent's environment and use its permission controls.

Redact before pasting: Logs and traces go to a third party; follow the organization's AI policy.

The fix still ships the normal way: Whatever the panes agree on goes through the same Git workflow as any other change; no agent gets direct write access to anything that matters.
