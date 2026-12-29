# Legal research assistant for Indian IT and data protection law

Ask a question about Indian IT or data protection law and get an answer that names the section it came from. The app answers only from the four laws it holds. If they don't cover the question, it says so and lists the closest sections.

It is meant for law-firm associates. The AI model runs on your own computer, so questions are not sent to an outside service.

It is a research aid and does not give legal advice.

Go to: [What you need](#what-you-need) | [Install it](#install-it) | [Without Docker](#install-without-docker) | [Questions to try](#questions-to-try) | [Using the app](#using-the-app) | [Settings](#settings) | [If something goes wrong](#if-something-goes-wrong) | [Remove it](#remove-it)

## What it does

- Four laws are included as official PDFs and split into 224 sections, rules and schedules.
- Search looks for the words in your question and also for text with a similar meaning.
- Before showing an answer, the code checks that every place it cites, such as Rule 3(1)(d), is in the text the search found. If the check fails, it asks the model once more, then refuses to answer.
- Each citation in an answer links to the full text of the section.
- Answers warn you when a cited section has been removed or is not fully in force.
- You can add another Act or set of rules as a PDF or HTML file.
- Research threads keep the questions and answers for each matter. You can pin sections and print a research note.
- The evaluation page runs 50 test questions and shows the score.
- The app has a login, a health page and a usage log.

| Law | Sections or rules | Schedules |
|---|---|---|
| Information Technology Act, 2000 | 125 | 1 |
| Digital Personal Data Protection Act, 2023 | 44 | 1 |
| Digital Personal Data Protection Rules, 2025 | 23 | 7 |
| IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 | 23 | 0 |

## What you need

- Windows 10 or 11, or a Mac
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), which runs the app
- [Ollama](https://ollama.com/download), which runs the AI models
- 16 GB of memory is recommended. The AI models use about 6 GB while the app is answering
- About 15 GB of free disk space. On Windows, this is on drive C unless you [use another drive](#windows-use-another-drive)
- An internet connection for the installation. After that, the app works without one

A graphics card is not required, but it makes answers much faster. On an Apple M4 Mac most answers took less than 15 seconds. The same computer needed up to a minute without its graphics chip, and an older laptop can need several minutes.

I tested the app on an Apple M4 Mac with 32 GB of memory. I also installed it on a Windows 11 PC and checked the main features there. I have not tested it on Linux.

## Install it

### 1. Install Docker Desktop and Ollama

**On a Mac:** install both from the links above.

**On Windows:** Docker Desktop needs a Windows feature that is often turned off, so turn it on first.

1. Right-click the Start button and open PowerShell or Terminal as administrator.
2. Run this command, then restart the computer:

```powershell
wsl --install --no-distribution
```

3. If drive C has less than 15 GB free, follow [Windows: use another drive](#windows-use-another-drive) instead of the next step.
4. Install Docker Desktop and Ollama from the links above. In the Docker installer, choose **All-users installation** and **WSL 2** if it asks.

**On both:** open Docker Desktop and Ollama. Wait until Docker Desktop says that the engine is running.

### 2. Open a terminal in the project folder

Unzip the file first. On Windows, right-click the zip file and choose **Extract All**.

- Windows: open the unzipped folder that contains this README, right-click an empty space and choose **Open in Terminal**. If you don't see it, click the address bar of the folder, type `powershell` and press Enter.
- Mac: open Terminal, type `cd` and a space, drag the unzipped folder into the window and press Enter.

### 3. Start the app

```bash
docker compose up
```

The first start builds the app, downloads the two AI models (3.7 GB) and loads the four laws. Wait for the line that starts with `Ready.`

### 4. Open the app

Open <http://127.0.0.1:8000> in your browser and create your account. Then ask a question.

### How long it takes

Most of the time is spent on downloads:

| Download | Windows | Mac |
|---|---|---|
| Docker Desktop | 0.6 GB | about 0.6 GB |
| Ollama | 2.1 GB | much smaller |
| AI models | 3.7 GB | 3.7 GB |

The models take about 5 minutes at 100 Mbps and 10 minutes at 50 Mbps. If Docker Desktop and Ollama are already installed, a connection of 50 Mbps or faster should be enough to finish within 15 minutes. Loading the laws took half a minute on the test computer and can take several minutes on a slower one.

### Stop and start again

Press Ctrl+C in the terminal to stop the app. To start it again, open Docker Desktop and Ollama and run `docker compose up` in the project folder. It takes a few seconds, because everything is already downloaded. Your account and threads are kept.

### Windows: use another drive

These steps put Docker Desktop, Ollama and the models on drive D. Drive C still needs a few GB for Windows itself. Turn on the Windows feature first, as described in step 1 of the installation.

1. Create the folder `D:\Setup` and move both installers into it.
2. Open PowerShell as administrator and install Docker Desktop. Choose **All-users installation** and **WSL 2**:

```powershell
Start-Process 'D:\Setup\Docker Desktop Installer.exe' -Wait -ArgumentList 'install','--installation-dir=D:\Docker','--wsl-default-data-root=D:\DockerData'
```

3. Open a normal PowerShell window and choose the folder for the models:

```powershell
setx OLLAMA_MODELS "D:\OllamaModels"
```

4. Close that window, open a new one and install Ollama:

```powershell
D:\Setup\OllamaSetup.exe /DIR="D:\Ollama"
```

Open Docker Desktop and Ollama, then continue with step 2 of the installation.

## Install without Docker

Use this if you can't install Docker Desktop. You need [Python](https://www.python.org/downloads/) 3.11 or newer and Ollama. Open Ollama, then run these commands in the project folder.

On Windows:

```powershell
py -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python -m app.start
```

On a Mac or Linux:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements.txt
```

```bash
.venv/bin/python -m app.start
```

Wait for the line that starts with `Ready.`, then open <http://127.0.0.1:8000>. To start the app again later, run only the last command.

The app keeps its data in the `data` folder when you run it this way. Docker keeps its data separately, so an account made in one is not in the other.

## Questions to try

| Question | What to expect |
|---|---|
| What is the punishment for identity theft? | An answer citing IT Act, Section 66C |
| How soon must a personal data breach be reported to the Data Protection Board? | An answer citing DPDP Rules, Rule 7, with a warning that it is not yet in force |
| Is section 66A still valid? | It is no longer law, with a warning that it is omitted |
| What is the penalty under the DPDP Act for not taking reasonable security safeguards? | Up to 250 crore rupees, citing DPDP Act, Schedule, with a warning that it is not yet in force |
| Does the IT Act apply to a will? | No, citing IT Act, First Schedule |
| What is the punishment for murder? | No answer, because these laws don't cover it |

## Using the app

### Keep research for a matter

1. Open **Threads**, type a name for the matter and click **Start thread**.
2. Ask questions inside the thread. Each answer is saved, and so is each refusal. A question can have up to 1,000 characters.
3. Open **Sections searched** under an answer and click **Pin** beside a section that matters.
4. Click **Open the printable note**, then **Print**. The note has your questions and answers, followed by the full text of the pinned places. To get a PDF, choose "Save as PDF" in the print window.

You can take back a pin with **Unpin** and delete a saved answer with **Remove this answer**.

A question asked on the first page is not saved. The model doesn't remember earlier questions, so write each one in full.

### Browse and search the laws

Open **Library** and click a law to see its sections. The search box finds the ten closest places. It always shows ten, even when none of them fits well.

### Add a law

1. Open **Add a law**.
2. Type the full name and a short name. The short name appears in citations, for example `RTI Act`.
3. Choose whether its parts are called sections or rules, choose the file and click **Add this law**.
4. Compare the list on the next page with your file. The page also names any missing numbers.

The file must be in English and no larger than 20 MB. Schedules are not added. A scanned PDF can't be read, and the app tells you so. Answers that cite a law you added carry a warning, because the app can't know whether that law has changed since.

To delete a law you added, open it in the library and click **Remove this law**. The four laws that come with the app can't be removed this way.

### Test the answers

Open **Evaluation** to see the 50 test questions and click **Run the test questions**. It took 8 minutes on the test computer and can take over an hour without a graphics card. The page shows the progress and then the score, with each answer beside the section that was expected.

### Check that everything works

Open **Health** to see if Ollama, the models and the laws are ready. The same page shows how many questions were asked and how long they took. The log does not keep the questions, because they can name a client.

## Settings

Open `settings.toml` in a text editor, change it, then stop the app and start it again.

With Docker, times are shown in Indian time. To change that, edit the `TZ` line in `compose.yaml`.

`chat_model` is the model that writes the answers. The app downloads a new model at the next start.

| Model | Download | Correct citations | Correct refusals | Average time per question |
|---|---|---|---|---|
| `qwen3:4b-instruct` (default) | 2.5 GB | 37 of 40 (92%) | 10 of 10 | 9 seconds |
| `qwen3:8b` | 5.2 GB | 35 of 40 (88%) | 10 of 10 | 17 seconds |

Both scores are from the 50 test questions on the test computer.

## How it works

1. `app/start.py` checks Ollama, downloads missing models, loads the laws the first time and starts the app.
2. `app/load_laws.py` reads the PDFs, splits them into sections and smaller pieces, and saves them in a SQLite database. The `bge-m3` model turns each piece into numbers that represent its meaning.
3. When you ask a question, `app/search.py` runs a keyword search and a search by meaning, then takes results from each in turn until it has ten pieces.
4. `app/answer.py` sends those pieces and the question to the model, checks the citations in the reply and adds any warnings.
5. `app/main.py`, `app/login_pages.py` and `app/thread_pages.py` show the pages. `app/login.py` checks the login before every page.
6. `app/threads.py` saves threads, answers and pins. `app/upload.py` reads a law you add.
7. `app/evaluation.py` runs the test questions in [evaluation/questions.csv](evaluation/questions.csv).

Ollama runs outside Docker so that it can use the graphics card of a Mac.

[docs/ISSUES.md](docs/ISSUES.md) describes the problems I ran into and how I fixed them.

## Automatic tests

26 tests check the parser, the citation checker, the refusals and the login. They use a fake AI model, so they take a few seconds. With Docker:

```bash
docker compose run --rm app python -m unittest
```

Without Docker, use `.venv\Scripts\python -m unittest` on Windows or `.venv/bin/python -m unittest` on a Mac.

## Known limits

- The citation check proves that the cited place exists. It can't prove that the model understood it, so read the linked section before relying on an answer.
- The score checks the cited section, not the wording. An answer can cite the right section and still contain a mistake.
- An answer can be incomplete, for example by leaving out a condition or an exception. In an AI-assisted review of the 40 test answers against the law, 28 were correct, 8 were incomplete and 4 were wrong. Two of the wrong ones were refusals of questions that the law does answer.
- The IT Act Second Schedule (electronic signature methods) and the Intermediary Rules appendix (code of ethics) are not loaded yet.
- Laws come in many layouts, so a law you add may not split perfectly. If its headings are in the margin, the app uses the first words of the section as the heading.
- Some section texts still contain page numbers or footnotes from the PDF.
- There is one account for each installation. The app opens only on the computer where it runs.
- Research threads can't be renamed or deleted yet.
- The "in force" labels are typed in by hand from the official notifications. Most of the DPDP Act starts in May 2027, and the labels will need updating then.

## If something goes wrong

Start with the **Health** page. It shows what is missing and what to do.

| Problem | What to do |
|---|---|
| "Cannot connect to the Docker daemon", or an error with `dockerDesktopLinuxEngine` | Open Docker Desktop and wait until the engine is running, then try again |
| "no configuration file provided" | The terminal is in the wrong folder. Go to the folder that contains `compose.yaml` |
| "docker is not recognized" on Windows | Close PowerShell and open a new window. If Docker Desktop is not in the Start menu, its installation did not finish, so run the installer again |
| Docker Desktop on Windows needs "Virtual Machine Platform", WSL or virtualization | Open PowerShell as administrator, run `wsl --install --no-distribution` and restart. Then run the installer again and choose **All-users installation**. If it still asks, turn on virtualization in the BIOS, or [install without Docker](#install-without-docker) |
| "Ollama does not answer" keeps repeating | Open Ollama. The app continues by itself |
| "Could not download" a model | Check the internet connection and the model name in `settings.toml`, then start the app again |
| "address already in use" or "port is already allocated" | Another program uses port 8000. See below |
| "The AI model did not answer" | Open the Health page. If everything is OK there, the computer may be too slow for the model. The app waits up to 10 minutes |
| "This file has almost no English text to read" when adding a law | The PDF is probably a scan. Find a version whose text you can select with the mouse |
| You forgot the password | See below |

To use another port on Windows, run these two commands and open <http://127.0.0.1:8001>:

```powershell
$env:APP_PORT = "8001"
```

```powershell
docker compose up
```

On a Mac:

```bash
APP_PORT=8001 docker compose up
```

To make a new account, stop the app and run this command. Your threads are kept:

```bash
docker compose run --rm app python -m app.login
```

Without Docker, run `.venv\Scripts\python -m app.login` on Windows or `.venv/bin/python -m app.login` on a Mac.

## Remove it

This removes the app and its data, including your threads:

```bash
docker compose down --volumes --rmi local
```

To remove the AI models as well:

```bash
ollama rm qwen3:4b-instruct bge-m3
```

Then delete the project folder. Docker Desktop and Ollama can be uninstalled like any other program.
