---
title: "Vim Survival Mode"
---

Substrate. Dev Tools, Living in the Terminal. Vim Survival Mode.

[pause 1]

On a remote server, the editor that's installed is usually vi: often Vim itself, sometimes a minimal build (vim-tiny, BusyBox vi) that behaves the same for the basics. Opened cold, it seems broken: typed letters run commands instead of appearing, and there's no visible way out. That's modal editing, and five minutes of it is enough.

Vi (and its successor Vim) ships with almost every Unix-like system, which is why it's worth knowing even for people who never use it daily. (Minimal container images may have no editor at all; there, change the image or its configuration instead of editing a running container.) This page covers the modes, the four-step survival sequence, a few motions and edits, and one realistic hotfix from open to reload.

## The Most Important Rule: Modal Editing.

Unlike Notepad or VS Code, Vim is modal: the same key does different things depending on the current mode.

In the figure: Vim's modes around Normal mode, where you move, delete and copy. Press i to enter Insert mode and type text; press colon to enter Command mode for colon w, colon q, colon wq and colon q bang; press v to enter Visual mode and select text. Esc returns to Normal from each, and Enter also leaves Command mode. Lost? Press Esc, then you are in Normal mode.

Normal Mode: For moving around and deleting text. This is the default. Insert Mode: For actually typing text. Command Mode (Vim's docs say Command-line mode): For saving, quitting, and other editor-wide actions, typed after colon.

## Quick Start: Get Productive in 5 Minutes.

These four steps are the whole survival kit:

Get in: vi filename. Type stuff: Press i (to enter Insert Mode), then type your changes. Stop typing: Press Esc (to return to Normal Mode). Get out: Type colon W Q and press Enter to save and quit. (Or colon Q bang to quit without saving).

## Essential Motions.

In Normal Mode, letter keys move the cursor and edit text instead of typing it:

Basic Navigation.

These keys work in every vi, including the minimal builds where arrow keys misbehave.

h (left), j (down), k (up), l (right). w: Move forward one word. b: Move back one word.

Jumping Around.

They cross a large config file or long log in one keystroke.

gg: Go to the top of the file. G: Go to the bottom of the file. 0: Go to start of line. dollar sign: Go to end of line.

Quick Edits.

They fix mistakes without entering Insert Mode.

x: Delete a single character. dd: Delete the entire line. u: Undo the last change.

## Why Vim Matters for Platform Work.

Platform work happens on headless servers (no graphical interface) reached over SSH, where vi is almost always present and nothing else may be. Knowing the survival sequence means no editor is ever a blocker. Vim also appears unannounced: git commit without dash M, crontab dash E, kubectl edit, and visudo all open the default editor, which is often vi.

## Common Scenarios.

Three tasks cover most survival-mode use:

There are three to cover here.

First: Hotfix in Production.

A reverse proxy returns 502 Bad Gateway because its proxy pass line points at port 8081 while the app listens on 8080, and the fix is one character:

sudo vi slash etc slash nginx slash conf dot d slash app dot conf. slash proxy pass then Enter (search for the line). Move the cursor onto the wrong digit and press r then 0 (replace one character, staying in Normal Mode). colon W Q (save and quit). the expression on the page (validate the syntax, then load the new config; saving the file alone changes nothing).

This ends the immediate outage; it isn't the fix of record. Make the identical edit in the Git-tracked source, commit it, and let the pipeline apply it. If configuration management runs first, it overwrites the hand edit, which is the point: a break-glass edit shouldn't become permanent, undocumented drift.

Next: Searching Logs.

In a large file, search instead of scrolling:

slash pattern: Search forward for pattern. pattern: Search backward. n: Go to the next match. N: Go to the previous match.

Last: Copy or Paste (Vim Style).

Vim calls copying yanking and pasting putting:

yy: Yank (copy) a line. p: Put (paste) after the cursor. P: Put (paste) before the cursor.

## Key Takeaways.

Here are eight keys and, for each one, the action.

i: Enter Insert Mode.

Esc: Return to Normal Mode.

colon W: Write (Save) the file.

colon Q: Quit.

colon W Q: Save and Quit.

colon Q bang: Quit without saving.

slash text: Search for text.

u: Undo the last change.
