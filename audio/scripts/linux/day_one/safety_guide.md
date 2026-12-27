---
title: "The \"Don't Do This\" Guide"
---

Substrate. Linux, First Day on a Server. The Don't Do This Guide.

[pause 1]

Knowing what to do on a production server is only half the job. The other half is what not to do.

None of the mistakes in this guide are exotic. They're everyday commands and habits, which is why they keep causing self-inflicted outages, and experience doesn't make anyone immune to them. Each section names the danger, shows what goes wrong, and gives the safer way to get the same job done.

Read this before you do anything with sudo.

## The Cardinal Rules.

Three rules come before any specific command, because they apply to all of them.

## Rule 1: Don't Run Commands You Don't Understand.

A forum answer, a chat message, or an AI assistant suggests just run this:

The command is on the page.

Never do this. It downloads code you haven't seen, over an unencrypted connection anyone in between could tamper with, and runs it as root. Even from a trusted site, piping straight into a shell means running whatever arrives. If a vendor's install instructions really do use a script, download it, read it, and only then run it, or install from the distribution's package manager instead.

Even when a command looks harmless, understand each part before running it:

rm deletes things. greater than overwrites files. chmod 777 makes everything writable by everyone. dd can destroy disks.

When in doubt: ask someone, or look it up. Don't run it to see what happens.

## Rule 2: Don't Make Changes Without Understanding Impact.

Before changing anything, ask:

What does this change do? What could go wrong? How do I undo it? Is anyone else affected?

If you can't answer these questions, you're not ready to make the change.

## Rule 3: Test in Lower Environments First.

Teams keep separate environments so that changes can fail somewhere cheap first:

The page shows it.

A mistake in development affects you, one in staging affects your colleagues, and one in production affects customers. Never try a change in production for the first time when a staging environment exists.

## The Dangerous Commands.

A handful of commands do the most damage when they're run by mistake. Each one below has a legitimate use, so you will be tempted to run it.

## rm, Delete With Extreme Prejudice.

rm doesn't move files to a trash folder. It removes them, and on a server there's usually no undo short of restoring a backup.

Deletes every file on the system. GNU rm refuses a bare rm dash R F slash by default (a safeguard called dash dash preserve root), but the shell expands slash star into every top-level directory first, and the safeguard doesn't apply to those.

Deletes every user's home directory.

Deletes everything in the current directory, so it depends entirely on where you are.

Rm dash R F DIR. If the variable dollar DIR is empty or unset, this becomes rm dash R F slash. A script with this line is one missing setting away from disaster.

Danger: The -rf Flags.

dash R equals recursive: delete directories and everything inside them. dash F equals force: never ask for confirmation, and ignore files that don't exist.

Together, they delete everything without asking. One typo, or one empty variable, and the data is gone.

Safer habits:

Ls slash path slash to slash delete. Look at exactly what you're about to delete, using the same path you'll give rm.

Rm dash R I slash path slash to slash delete. dash R still recurses into directories, but dropping dash F and adding dash I makes rm interactive: it asks before deleting each file. Slower, and it catches the mistake before it happens.

## chmod 777, The Security Disaster.

A blanket 777 is the usual reaction to a Permission denied that's been fought for too long:

Chmod 777 slash var slash www slash app. Anyone on the system can now read, change, and run everything in the directory.

Chmod dash capital R 777 slash. Makes every file on the system writable by every account, including the ones that control logins and sudo. There's no practical way back; the server has to be rebuilt.

777 means: owner, group, AND everyone else can read, write, and execute.

What's wrong with this?

Any user on the system can modify your files. An attacker who gets even a minimal account can now modify everything. Some programs refuse files with loose permissions: SSH, for example, won't use a private key that other accounts can read.

What to do instead:

Ls dash L slash path slash to slash file. Check the current permissions first, and ask what they should be if you're not sure.

Chmod 640 slash path slash to slash file. Owner can read and write, group can read, everyone else gets nothing.

Chmod 750 slash path slash to slash directory. Owner has full access, group can enter and list, everyone else gets nothing.

## Restarting Services in Production.

Restarting a service, or the whole server, is one of the most common production changes, and one of the most disruptive:

The code is on the page.

These commands cause downtime. Even a quick restart drops the connections in progress.

Before restarting anything:

Is this production? What depends on this service? Is there a maintenance window? Have you told anyone? Is there a rollback plan?

Better approach:

Ask: Is it okay to restart nginx on prod? Check whether there's an on-call procedure. Schedule a maintenance window if needed. Use reload instead of restart where the service supports it.

Sudo systemctl reload nginx. nginx re-reads its configuration and starts new worker processes, while the old ones finish the requests they're serving. No connections drop.

Sudo systemctl restart nginx. A full stop and start: every connection in progress is dropped.

Not every service supports reload; systemctl show dash P Can Reload servicename tells you whether this one does.

## kill -9, The Last Resort.

When a process won't respond, kill -9 is often the first command people reach for. It should be the last:

Kill 4321. Sends SIGTERM, the default signal: a request to stop. The program can finish writing files, close connections and clean up before it exits.

Kill -9 4321. Sends SIGKILL, which the program never sees: the kernel ends it on the spot. Anything half-written stays half-written, temporary and lock files stay behind, and the program's own shutdown steps never run.

Send a plain kill first and give the process time to exit. Reach for -9 only when it's clearly stuck, and on a production server, only after telling the team. Better still, stop services with systemctl stop, which sends SIGTERM itself and escalates only after a timeout.

## Writing to System Files.

Shell redirection is the quickest way to change a file, and the quickest way to destroy one:

Replaces the whole file with one line.

Replaces the list of user accounts: nobody can log in.

Empties the log file, along with the evidence you might need.

The greater than operator overwrites a file; double greater than appends to it. One missing character turns an addition into a deletion.

Before writing to any file:

Is this a system file? Do you have a backup? Are you using greater than or double greater than? Have you tested this command?

Safer approach:

Sudo cp dash P slash etc slash hosts slash etc slash hosts dot backup. A backup first. dash P keeps the original's permissions and timestamps.

Sudoedit slash etc slash hosts. Edit through sudoedit, covered below.

Diff slash etc slash hosts dot backup slash etc slash hosts. Check exactly what changed.

A warning: Where you put a backup matters.

Many services load every file in their configuration directories. On Debian and Ubuntu, nginx loads everything in sites-enabled, so a site dot conf dot backup there becomes a second, conflicting copy of the site. Keep backups out of directories a service reads from, or in your home directory.

## dd, The Disk Destroyer.

dd copies raw data straight onto devices, bypassing the filesystem entirely:

Overwrites the first disk with zeros: the operating system, the data, everything.

If you see dd in a command, check the of equals (output file) target twice. A wrong target destroys data instantly, with no confirmation.

## Things That Seem Safe But Aren't.

Some everyday actions look harmless, and cause more incidents than the obviously dangerous commands because nobody hesitates before them.

## Editing Config Files Directly.

Opening a system file in an editor with sudo is where many people start:

Sudo vim slash etc slash nginx slash nginx dot conf.

This isn't dangerous by itself, but:

One syntax error can break the service. You might accidentally save a half-finished edit. The editor runs as root, so anything it can do (including running shell commands) runs as root too.

The right tool: sudoedit.

sudoedit (also spelled sudo dash E) is the correct way to edit system files. It:

Makes a temporary copy of the file. Opens the copy in your own editor, running as you, not as root (chosen by the SUDO EDITOR, VISUAL or EDITOR environment variables, in that order). Writes back to the original only if you saved a change.

If you quit without saving, the original file is untouched.

Set your preferred editor (add this to your home slash dot bashrc):

Or vim, micro, and so on: whichever editor you prefer.

After editing, test and reload:

Sudo nginx dash T. Checks the new configuration for errors without applying it.

Sudo systemctl reload nginx. Only reload if the test passes.

## Running Scripts Without Reading Them.

A script from a colleague's directory or a ticket attachment runs with whatever privileges you give it:

Sudo dot slash fix-everything dot sh.

Always read the script first:

Less dot slash fix-everything dot sh.

Look for rm, dd, chmod, service restarts, downloads (curl, wget), or anything you don't understand.

## Copying Commands from the Internet.

A command copied from a forum answer, a blog post, or an AI assistant might be:

Outdated. Written for a different Linux distribution. Missing context. Wrong in a way that only shows on your system. Malicious (rare but possible).

Always understand before running:

What does each part of the command do? Is this appropriate for your system? What's the worst that could happen?

The same applies with more force to AI coding tools that can run commands themselves. Don't give one a shell on a production server; anything it runs there, it runs with your access.

## Production Safety Checklist.

The rules above, as a list to run through before any change in production:

yes: Do I understand what this command does?

yes: Have I tested this in a lower environment?

yes: Do I have a rollback plan?

yes: Have I made a backup (if applicable)?

yes: Does anyone else need to know?

yes: Is there a change management process I should follow?

yes: Am I comfortable explaining this to my team lead?

If any answer is no, stop and get help.

In the figure: Four questions in a row: do I understand it, was it tested somewhere lower, can I roll it back, is there a backup. Four yes answers lead to running it. Any no leads to stopping and getting help.

## When Things Go Wrong.

Mistakes happen to everyone who works on servers; what matters is the next ten minutes.

## Don't Panic.

Panic leads to a second, worse mistake. Take your hands off the keyboard for a moment.

## Stop Making Changes.

Don't try to fix it with more commands. Each one changes the evidence and can make it worse.

## Document What Happened.

What command did you run? At what time? On which server? Your shell history (history pipe tail -20) has the exact commands.

## Ask for Help.

Tell your team immediately. The longer you wait, the worse it gets.

Hey, I ran command on server at time and now symptom. I need help.

That message gets help faster than anything you'll try alone.

## Learn from It.

Every outage is a chance to make the next one less likely. Good teams hold blameless postmortems: reviews that look for what in the system allowed the mistake, not for someone to blame.

## The Escape Hatches.

When something is going wrong, three moves stop the damage or undo it.

## Ctrl plus C, Stop Current Command.

If a command is running and you want to stop it, press:

The page shows it.

It sends SIGINT, which asks the command to stop; most stop at once.

## Undo Recent File Edit.

If you just edited a file and the service is broken:

The code is on the page.

## Check What Changed.

diff compares the backup with the current file and prints only the lines that differ:

The command is on the page.

## The Golden Rules Summary.

Understand before you run: don't execute commands blindly. Test in staging first: production is not for experiments. Make backups: before changing any config file, and outside the directories services read. Ask if unsure: nobody knows everything. Communicate: tell people before and after changes.

Have a rollback plan: know how to undo. Stay calm: panic makes mistakes worse.
