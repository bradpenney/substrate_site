---
title: "Terminal Multiplexing with tmux"
---

Substrate. Dev Tools, Living in the Terminal. Terminal Multiplexing with tmux.

[pause 1]

When an SSH connection drops during a long-running database migration, the shell it was running in usually goes with it, and the migration may be killed partway through. Inside tmux, the migration keeps running, and reconnecting picks up the same terminal mid-command. Run anything risky or slow inside a multiplexer.

tmux (terminal multiplexer) runs terminal sessions inside a server process on the remote machine, so they survive the connection that started them, and divides one terminal into windows and panes. This page covers installation, the three commands that matter most, how sessions, windows and panes nest, the prefix-key shortcuts, and three working scenarios.

## Installation.

tmux is packaged everywhere; install it on the servers you connect to, since that's where sessions need to survive:

The page covers this for Linux, macOS, and Windows.

For Linux, the commands are on the page.

Now, for macOS.

Brew install tmux.

Now, for Windows.

tmux is a Unix tool with no native Windows build. Use it inside WSL:

The command is on the page.

## Quick Start: The 3-Command Survival Guide.

Three commands deliver most of the value:

Start a session: tmux new dash S my-work. Detach (Leave it running): Press Ctrl b then d. Attach (Get back to it): tmux attach dash T my-work.

## How Tmux Works.

tmux sits between the terminal emulator and the shell. A server process hosts sessions; each session holds windows (like tabs), and each window can be split into panes. The shells are children of the tmux server, not of the SSH connection, which is why they outlive it.

In the figure: tmux as nested containers. A tmux server, which keeps running when you disconnect, holds two sessions: Incident-123 and Maintenance. Session Incident-123 holds Window 1: Logs and Window 2: Editor. Window 1 is split into two panes, one running tail dash F access dot log and one running htop. One session per task: detach from one, attach to another.

## The Prefix Key.

Most tmux shortcuts start with a prefix, Ctrl b by default: press the prefix, release it, then press the command key. Split names are a common source of confusion, so this page names them by result:

Window Management.

Different tasks (logs, editing, monitoring) get separate tabs within one SSH session.

Prefix plus c: Create a new window. Prefix plus n p: Next or Previous window. Prefix plus 0-9: Jump to specific window.

Pane Management.

Logs and a working shell sit side by side in the same view.

Prefix plus percent: Split side by side (left and right; split-window dash H). Prefix plus double quote: Split stacked (top and bottom; split-window dash V). Prefix plus Arrow Keys: Move between panes. Prefix plus z: Zoom (maximize) the current pane.

Session Management.

Work persists across dropped connections and closed laptops (not server reboots: the tmux server dies with the machine).

tmux ls: List running sessions. tmux attach: Reconnect to the last session. Prefix plus d: Detach (disconnect without killing).

## Why Tmux Matters for Platform Work.

For platform work, tmux provides resilience (work survives the connection) and multitasking (several views at once), and each shows up in a common scenario.

## Common Scenarios.

There are three to cover here: Connection Resilience, Incident War Room, and Shared Troubleshooting.

First: Connection Resilience.

Run risky operations (a package upgrade, a database migration) inside a tmux session. If the VPN drops or the Wi-Fi flutters, the operation continues on the server; reconnect and the same terminal is there, mid-command.

Next: Incident War Room.

Split one window into four quadrants (logs, resource usage, cluster state, and a free shell):

Top Left: tail dash F the error logs. Top Right: htop for system resources. Bottom Left: kubectl get pods dash W. Bottom Right: A shell for active troubleshooting.

Tmux new dash D dash S incident-123. Create the session detached (dash D), so the following commands can shape it before attaching.

Tmux split-window dash H dash T incident-123. Split side by side: left and right halves.

Tmux split-window dash V dash T incident-123. Split the active (right) pane top and bottom: three panes so far.

Tmux split-window dash V dash T incident-123 port 0 dot 0. Split pane 0 (the left half) top and bottom: four quadrants.

Type each pane's command after attaching, or pass it as the last argument to split-window. Multiple AI CLIs, One tmux Session uses the same mechanics to put AI assistants side by side.

Last: Shared Troubleshooting.

Two people logged into the same server account can attach to the same tmux session and see each other's typing in real time: screen sharing for pair-debugging, with no extra software.

Tmux attach dash T shared-debug.

Both run this against the same session name. tmux attach dash R attaches read-only, for someone who should watch but not type. Sharing across different accounts needs the server socket opened up (server-access in tmux 3.3 and later); keep in mind that anyone attached can type into a root shell if one is open.

## Key Takeaways.

Here are seven actions and, for each one, the command or shortcut.

Prefix: Ctrl b (Default).

New Session: tmux new dash S name.

Detach: Prefix plus d.

Attach: tmux attach dash T name.

Split side by side: Prefix plus percent (split-window dash H).

Split stacked: Prefix plus double quote (split-window dash V).

Zoom Pane: Prefix plus z.
