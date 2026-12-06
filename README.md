<h1 align="center">Stack</h1>
<p align="center"><b>Your desktop command centre: tasks, AI agents and your team, live on a Dynamic Island.</b><br>
A black pill at the top of your Windows 11 screen that shows what matters right now: your focus timer, your music, what your AI agents are doing, and what your team just sent you. Behind it, one place for your plans.</p>

<p align="center"><a href="https://github.com/Kushagratriest/stack-releases/releases/latest"><b>Download for Windows 11 →</b></a></p>

<p align="center"><img src="assets/stack-island.png" alt="Stack's Dynamic Island: timer pill with progress ring and an album-cover bubble" width="640"></p>

## What it does

- **A Dynamic Island for Windows.** A black pill at the top of the screen with your focus timer. Music from any player (Spotify, YouTube in a browser, …) pops out as a cover bubble. Hover for the timer or music card, press **Ctrl + Space** anywhere to jot a task, and get notifications with real buttons. It stays visible over full-screen apps.
- **Your AI agents, working together.** Stack connects itself to Claude Desktop, Claude Code, Antigravity and Cursor through its built-in MCP connector, including tools you install later. Ask any of them *"add this plan to Stack"* or *"what's on my plate today?"*, let them hand work to each other, and see what every AI session is doing (working, needs you, finished) on Stack's AI page.
- **Team stacks.** Send teammates tasks, plans and questions, and get replies, delivered instantly to their island.
- **Plans and to-dos.** Projects and tasks with dates, plus plans your AI tools add for you, all on one board.
- **A downloads sorter that asks first.** Rules you pick on first run (college files into subject folders, screenshots, WhatsApp images). Stack proposes each move on the island and only moves after you say yes. Every move can be undone, and nothing is ever deleted without you.

### Built for students too

- **Builds your course from your files.** Tell Stack what you're studying (e.g. *TMA316*). It searches the folders you choose, by file name and inside your PDFs, finds the syllabus and past papers, and turns the syllabus into units and topics. Nothing is hard-coded to any college or course.
- **Shows what past papers actually ask.** Every past-paper question is matched to a topic, so each unit shows which topics come up most and the real questions behind them.
- **Plans your study time.** A study plan built from your units and hours, linked both ways: give a unit more time and the plan follows; edit the plan and the unit's planned hours update.

<p align="center"><img src="assets/stack-study.png" alt="Stack's Study page: timer card, units and plan side by side" width="860"></p>

## The Stack MCP connector (in preparation)

One connector that links Stack to the AI tools you already use: **Claude, Claude Code, Antigravity and Cursor**. Stack registers it for you, including tools you install later, so you can:

- say *“add this plan to Stack”* in Claude or Antigravity and get real tasks with dates;
- ask *“what's on my plate today?”* or *“what do past papers ask about Probability?”*;
- see every AI session's status (working, needs you, finished) on Stack's AI page.

It already ships inside Stack for Windows. A standalone connector for people who don't use Stack is being prepared. [Watch this repo](https://github.com/Kushagratriest/stack-releases) to hear when it lands.

## The Dynamic Island is open source

<p align="center"><img src="dynamic-island/docs/demo.gif" alt="The island: compact timer, timer card, album-cover bubble, music card, quick note and a notification" width="560"></p>

The island at the heart of Stack is open source under the GPL-3.0, in [`dynamic-island/`](dynamic-island). It runs on its own too: focus timer, now playing from any player with cover art and controls, **Ctrl + Space** quick notes, and a small local API so any app can push a timer or a notification.

Developers: fork it, improve it, send a PR. Improvements flow back into Stack. Everyone else: Stack is the full version, with the island wired into your study plan, your team and your AI agents.

## Install

1. Download **StackSetup-&lt;version&gt;.exe** from the [latest release](https://github.com/Kushagratriest/stack-releases/releases/latest). Only that file is needed.
2. Run it. No admin rights are required.
3. If Windows shows *"Windows protected your PC"*, choose **More info → Run anyway**. The installer isn't code-signed yet.
4. Follow the short first-run setup.

**Updates are automatic.** Stack checks for new versions in the background; when one is ready, the island shows *Restart to update*.

## Privacy

- Your files, study data and AI-session history stay on your PC. Scanning reads only the folders you tick, and nothing is uploaded.
- Team stacks go through a private relay and need a personal team key; without one, the relay refuses every request.
- Stack changes your AI tools' settings only if you leave *"Connect my AI tools"* ticked during setup, and it keeps a backup of each file it edits.

## FAQ

**Does it work on macOS?** Not from this page yet. A Mac version exists and is being prepared for release.

**Why do the release pages list "Source code"?** GitHub adds those archives to every release automatically. They contain this page and the open-source Dynamic Island; the rest of Stack's source is private.

**Can I use the island without Stack?** Yes: see [`dynamic-island/`](dynamic-island). It's GPL-3.0, so keep the credit and share your changes.

**Found a bug or have an idea?** [Open an issue](https://github.com/Kushagratriest/stack-releases/issues) with a screenshot.

---
<sub>Requirements: Windows 11 (64-bit). Made by Kushagra Bhushan.</sub>
