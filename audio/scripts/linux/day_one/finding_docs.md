---
title: "Finding Documentation"
---

Substrate. Linux, First Day on a Server. Finding Documentation.

[pause 1]

Being handed access to a server running an application nobody has explained is a common first day. It's clearly running. Config files sit in slash etc and something is deployed in slash opt, but what it does, how it's put together, and what the team intended are not obvious at first.

Before asking anyone, ask the server. Linux carries a manual for nearly every installed command and file format, systemd records exactly how each service is started, and application teams leave a trail in READMEs, deployment scripts, Git history and config comments. This article works outward through those sources, from the system's built-in manual to the application's own history.

In the figure: Six questions, each matched to its source: how a command works, man and dash dash help; what runs here, systemctl list-units and systemctl cat; what the team meant, README files and deploy scripts; how a package behaves, rpm dash Q D and slash usr slash share slash doc; who changed it, git log and git blame; what it is set to do, the files in slash and so on.

## The Built-in Manual System.

The first source is the one most often skipped: Linux ships a manual for installed commands and file formats. It's always there, it works offline, and it describes the exact version installed on this server, which online documentation may not.

## man, The Manual.

man followed by a command's name opens its manual page:

The code is on the page.

The page opens in a pager, the same kind of viewer as less. Every page follows the same layout, here for systemctl:

The page shows it.

Navigating man pages:

Space: Page down.

b: Page up.

slash pattern: Search forward.

n: Next match.

N: Previous match.

q: Quit.

Jump straight to a section by searching for its heading. Type slash OPTIONS (the caret means at the start of a line) and press Enter, instead of reading from the top.

## Man Page Sections, The Hidden Power.

Man pages are organized into numbered sections, and the number in a page's heading, like the 1 in SYSTEMCTL 1, says which. Three matter most on a server:

1: User commands (man ls, man grep).

5: Config file formats: what every setting in a config file means.

8: System administration commands (man sshd).

man searches the sections in order and opens the first page it finds, so man sshd config works without a number. The number matters when one name exists in two sections. crontab is both a command and a file format, and man crontab opens the command; ask for section 5 to get the format:

Man 5 crontab. The cron schedule file format. man crontab alone gives crontab 1, the command that edits it.

Man 5 sshd config. Every setting in the SSH server's config file, slash etc slash ssh slash sshd config.

Man 5 fstab. The filesystem table, slash etc slash fstab: which disks are mounted where at boot.

Man 5 sudoers. The sudo rules file covered in Understanding Your Permissions.

When you meet a config file you don't understand, try man 5 followed by the file's name. When it exists, it explains every option the file can contain.

A tip: What if there's no man page?

Some software doesn't ship a section-5 page, and minimal installs and containers often leave man pages out entirely. nginx, for example, has only nginx 8, for the command; its configuration is documented online. When man prints No manual entry, try:

Less slash etc slash nginx slash nginx dot conf. The config file itself, which is often heavily commented.

Any documentation the package installed.

For production services, the project's official documentation is often more complete than the man page anyway. Check that it matches the installed version (nginx dash V).

## --help, Quick Reference.

For a fast summary without opening a pager, most commands accept dash dash help (some, like nginx, use dash H):

The code is on the page.

The output is compact: the flags, a one-line description of each, and nothing more. It's the right tool when you remember a flag exists but not exactly how it's spelled:

The page shows it.

dash dash help is faster than man for looking up a flag. Use man when you need to understand how an option behaves.

## info, Extended Documentation.

GNU tools, including bash, the core file commands (coreutils) and find, keep their fullest documentation in info rather than in their man pages:

The code is on the page.

Press q to quit. If a GNU tool's man page feels thin, info usually has the complete reference.

## What the Server Tells You About Itself.

Before any application's documentation, let the server say what it is: what its administrators wanted you to know, which services it runs, and how each one starts.

## The Login Message.

The message of the day (MOTD) is the text shown at login, written by whoever manages the server. On a well-run system it tells new users exactly what they need to know:

Cat slash etc slash motd.

A useful MOTD might look like:

The page shows it.

Some systems assemble the message from several files (slash etc slash motd dot d on the RHEL family, slash run slash motd dot dynamic on Ubuntu), so if slash etc slash motd is empty, scroll back to what you saw when you logged in. An empty or generic message is information too: the server may be new, or nobody has set one up.

## What's Running Here.

systemctl lists every service systemd is running, which says what the server is for:

The command is on the page.

The output describes the server's purpose without a single document:

The page shows it.

Read it from the bottom of the stack up: chronyd keeps the clock right and sshd lets you in (both standard on any server), node exporter reports metrics to a monitoring system, nginx receives web traffic, and orders-api is the custom application it serves. That's this server's job, before reading a single config file. (On Debian and Ubuntu, the clock and SSH services are named chrony and ssh.)

## Read the Service File.

Once you know a service's name, systemctl cat shows its full unit file: how it starts, which user it runs as, what environment it needs, and what it depends on:

Systemctl cat nginx. Systemctl cat orders-api.

A unit file says a great deal in a few lines:

The code is on the page.

From this one file you know the application's binary is slash opt slash orders-api slash bin slash orders-api, its config is slash etc slash orders-api slash config dot yml, it runs as the orders user, it waits for the network before starting, and systemd restarts it five seconds after any crash.

A warning: Environment files often hold secrets.

Environment File equals names a file of settings passed to the application at startup, and it's a common place for passwords and API keys. systemctl cat shows only its path, which is safe. If you can read the file itself, don't copy its contents into a chat, a ticket or a terminal recording.

systemctl cat is often the best single command for learning how an application is actually deployed on this server, whatever its generic documentation says.

## Application Documentation.

The server's own records say how the application runs; the application's files say what it is and how it's meant to be operated. Three kinds are worth finding.

## README Files.

Developers almost always include a README. It's the first place to look for application-level context: what it does, how it's configured, and what it needs to run:

2 slash dev slash null discards error messages from directories you can't read. Without it, find prints a Permission denied line for every restricted directory, burying the results.

-maxdepth 4 stops find four levels down, which keeps the search quick. It goes before tests like dash name because it applies to the whole search.

Read them with less so you can scroll and search:

Less slash opt slash orders-api slash README dot md.

## Deployment Scripts.

Deployment scripts are documentation in executable form. They record how the application is built, configured, tested and deployed, often in more practical detail than any prose document:

The code is on the page.

Read them; don't run them:

Less slash opt slash orders-api slash scripts slash deploy dot sh. Less slash opt slash orders-api slash Makefile.

A deploy script shows which commands start the application, which environment variables it needs, and what the rollback procedure is. That kind of knowledge often lives nowhere else.

A warning: Scope Your Searches.

Searching from slash can take minutes on a busy server, and it reads through every mounted filesystem, network shares included. Always scope searches to specific directories such as slash var, slash opt, slash home and slash usr slash local, and use 2 slash dev slash null to hide errors from directories you can't read.

## Package Documentation.

Software installed through the system's package manager usually brings documentation with it, in slash usr slash share slash doc. (Minimal installs and container images often leave it out to save space.) The most useful part is often the package's changelog, which records what the distribution changed in the upstream software, including security fixes backported to an older version:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

Rpm dash Q D nginx. Lists every documentation file the nginx package installed.

The distribution's changelog for the package, newest entry first: version updates, patches, and the Common Vulnerabilities and Exposures (CVE) numbers of security fixes.

Now, for Debian or Ubuntu.

Ls slash usr slash share slash doc slash nginx. The package's documentation directory. A README dot Debian file here, when there is one, explains how Debian's packaging differs from the upstream software.

The distribution's changelog for the package. zless reads compressed files directly.

Distribution packages don't always behave like the upstream project's documentation describes. Distributions change default paths, split configuration into extra files, and backport security fixes without changing the version number, so a server running nginx 1.20 may well have fixes from much later. The package's own documentation and changelog explain the differences.

## Git History on the Server.

When application code is deployed as a Git repository, its history is a record of what the team changed and why. Find the repositories first:

The command is on the page.

Once you've found one, read its recent history:

Git dash capital C slash opt slash orders-api log dash dash oneline -20. dash capital C slash opt slash orders-api runs git as if you had cd'd into that directory first. dash dash oneline condenses each commit to one line: its short ID and summary.

Five commits, and you know this application has had connection pool problems, timeout trouble with an external provider, and an emergency rollback recently. A README won't tell you that.

A tip: Detected dubious ownership.

If git refuses with fatal detected dubious ownership in repository, the repository belongs to another user, typically the account that deploys the application. Since Git 2.35.2, git refuses to work in other people's repositories by default, because a repository's own settings can make git run commands. To read the history of one repository you trust, allow it for that single command:

The command is on the page.

dash C sets the option for this one command only, and changes no configuration.

To see the history of a single file, and who last changed each of its lines:

dash dash separates git's options from the file path, so a path that happens to match a branch name isn't mistaken for one.

blame shows who last changed each line of the file, and in which commit.

git blame shows each line's commit ID, author, date and content:

The page shows it.

The authors in the history are the people who know this code. Their names tell you who to ask; the commit messages tell you which questions are worth asking.

## Config Files as Documentation.

Config files are the ground truth of how a service is actually running. Documentation describes the defaults and the options; the config file shows what was chosen, and, when it's commented, why. nginx keeps its configuration in a slightly different layout on each family:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

Ls slash etc slash nginx slash conf dot d. Each site's configuration is a dot conf file here, loaded by the main nginx dot conf.

Now, for Debian or Ubuntu.

Ls slash etc slash nginx slash sites-enabled. The sites nginx actually serves. Each entry is usually a link to a file in sites-available, so a site can be switched off by removing the link without deleting its configuration.

Read the main configuration with less:

Less slash etc slash nginx slash nginx dot conf.

Well-maintained config files carry comments explaining the decisions that weren't obvious:

The code is on the page.

When config files aren't commented, search them for the settings that matter:

dash R searches every file under the directory; dash capital E lets pipe mean or, so one search finds all three settings.

## Key Takeaways.

Here are eight sources and, for each one, the commands and what it tells you.

Built-in help: commands, man cmd, man 5 config, cmd dash dash help; what it tells you, How commands and config files work.

System state: commands, systemctl list-units, systemctl cat svc; what it tells you, What's running and how it's deployed.

Login message: commands, cat slash etc slash motd; what it tells you, What the team wants you to know.

README files: commands, find dot dot dot dash name README star; what it tells you, Application purpose and setup.

Deploy scripts: commands, find dot dot dot dash name deploy star; what it tells you, How it's actually built and deployed.

Package docs: commands, rpm dash Q D pkg, slash usr slash share slash doc slash pkg; what it tells you, What the distribution changed.

Git history: commands, git log, git blame; what it tells you, What changed, when, and who decided it.

Config files: commands, ls slash etc slash svc, grep dash R key slash etc slash svc; what it tells you, How the service is actually configured.
