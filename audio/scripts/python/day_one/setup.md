---
title: "The Clean Setup"
---

Substrate. Python, Getting Started. The Clean Setup.

[pause 1]

Before the first script comes one setup decision that's easy to get wrong: where your libraries get installed. Most Linux distributions ship a system Python that the operating system (OS) itself depends on: firewalld, cloud-init, and on Red Hat Enterprise Linux (RHEL) the dnf package manager are Python programs. Installing your own libraries into that interpreter can upgrade a package one of those tools needs, and break the tool.

This page sets up the alternative: a supported Python version, an isolated environment per project, and a scratchpad for trying ideas, so nothing you install can reach the OS.

## The Concept: Isolation.

A virtual environment (venv) acts as a protective layer between your automation scripts and your operating system.

In the figure: Two isolated worlds. Your operating system has the system Python, which its critical tools, the package manager and system scripts, depend on: install into it and you can break the OS. Your virtual environment has your script, a local Python binary and local libraries such as requests and pyyaml: delete the folder and the system is untouched.

## 1. Don't Use System Python.

If which python3 prints slash usr slash bin slash python3, that's the system Python (on macOS, slash usr slash bin slash python3 is a stub that offers to install Apple's developer tools; install Python from python.org or Homebrew instead).

The rule: never run pip install against the system Python. Debian, Ubuntu, and other distributions that adopt PEP 668 enforce it: pip install outside a virtual environment fails with error externally-managed-environment. Don't reach for dash dash break system packages; the error is the safeguard working.

Use a supported version. The examples on this site run on any Python from 3.11 up; as of late 2026, 3.10 and older no longer get security fixes (see the release status page). Check with python3 dash dash version. On RHEL 9, whose default python3 is 3.9, install a newer one alongside it (sudo dnf install python3 dot 12) and create your environments with python3 dot 12.

## 2. Creating Your First Virtual Environment.

A virtual environment is just a folder with a link back to the Python interpreter and its own site-packages folder, where libraries are installed. Creating one takes three commands:

The code is on the page.

Once activated, your prompt usually changes to show.venv. Now python runs the interpreter through that folder, and pip install requests saves the library into dot venv, not your system folders. Deleting dot venv removes everything you installed.

A tip: Faster tooling built on the same idea: uv and pipx.

uv creates and fills virtual environments much faster than pip (uv venv, uv pip install), and can manage Python versions too. pipx installs Python command-line tools (such as ansible-lint or yamllint) each into its own hidden environment, so they're on your PATH without touching the system Python. Both use virtual environments underneath; learn venv first and they hold no surprises.

## 3. Dependency Management (The Requirements File).

In bash, if a script needs jq, you hope it's installed or add a check for it. In Python, you record your requirements in a file so your teammates (and your continuous integration and delivery, or CI CD, pipeline) can rebuild the same environment.

When a teammate clones the repository, they create their own dot venv and run pip install dash R requirements dot txt. pip freeze pins every package to an exact version, including the libraries your libraries pulled in, which is what makes the rebuild repeatable; rerun it whenever you add or upgrade a package.

## 4. The REPL: Your Scratchpad.

The REPL (Read-Eval-Print Loop) is what you get when you type python (or python3) and press Enter. It's the equivalent of running commands directly in your terminal before putting them in a dot sh file.

Use the REPL when:

You aren't sure what a JSON (JavaScript Object Notation) response looks like. You want to test a regex pattern. You need to see if a specific import works.

The GitHub endpoint returns a random line each call, so your output will differ.

## 5. Summary Checklist.

This is the setup in one table:

Use a supported Python (3.11 or more): Older versions get no security fixes.

Use venv: Protects your OS from library conflicts.

pip freeze greater than requirements dot txt: Pins exact versions so CI CD installs what you tested.

Use the REPL: Fast feedback loop for testing logic fragments.

Add dot venv to dot gitignore: Never commit the environment itself, only the instructions to build it.
