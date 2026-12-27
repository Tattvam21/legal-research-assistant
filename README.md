# Legal research assistant for Indian IT and data protection law

Ask a question about Indian IT or data protection law and get an answer that names the section it came from. The app answers only from the four laws it holds. If they don't cover the question, it says so and lists the closest sections.

It is meant for law-firm associates. The AI model runs on your own computer, so questions are not sent to an outside service.

This is work in progress on a five-day project. It is a research aid and does not give legal advice.

Go to: [What you need](#what-you-need) | [Set it up](#set-it-up) | [Questions to try](#questions-to-try) | [Using the app](#using-the-app) | [If something goes wrong](#if-something-goes-wrong) | [Remove it](#remove-it)

## What works now

- Four laws are loaded from official PDFs and split into 224 sections, rules and schedules.
- Search looks for the words in your question and also for text with a similar meaning.
- Before showing an answer, the code checks that every place it cites, such as Rule 3(1)(d), is in the text the search found. If the check fails, it asks the model once more, then refuses to answer.
- Answers warn you when a cited section has been removed or is not fully in force.
- Each result links to the full text of the section.
- The library page lists every section of each law and has its own search.
- You can add another Act or set of rules as a PDF or HTML file.
- Research threads keep the questions and answers for each matter. You can pin sections and print a research note.

| Law | Sections or rules | Schedules |
|---|---|---|
| Information Technology Act, 2000 | 125 | 1 |
| Digital Personal Data Protection Act, 2023 | 44 | 1 |
| Digital Personal Data Protection Rules, 2025 | 23 | 7 |
| IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 | 23 | 0 |

## What you need

- [Python](https://www.python.org/downloads/) 3.11 or newer
- [Ollama](https://ollama.com/download), which runs the AI models
- About 7 GB of free disk space, mostly for the models
- About 8 GB of free memory while the app is answering
- An internet connection for the setup. After that, the app works without one

I tested the setup on an Apple M4 Mac with 32 GB of memory, using Python 3.11 and 3.14. I have not tested it on Windows or Linux.

## Set it up

The model downloads in step 2 take the most time: about 9 minutes at 100 Mbps, or 17 minutes at 50 Mbps. The other steps take a few minutes.

1. Unzip the file. Open a terminal and go to the unzipped folder, the one that contains this README. If it is in your Downloads folder:

   ```bash
   cd ~/Downloads/legal-research-assistant
   ```

   Check your Python version. It must be 3.11 or newer:

   ```bash
   python3 --version
   ```

   If it is older, install a newer one from the link above and open a new terminal.

2. Install Ollama and open it. Then download the model that writes the answers (5.2 GB):

   ```bash
   ollama pull qwen3:8b
   ```

   Download the model used for search by meaning (1.2 GB):

   ```bash
   ollama pull bge-m3
   ```

   Check that both names are in the list:

   ```bash
   ollama list
   ```

3. Create a virtual environment, which keeps this app's packages separate from the rest of your computer:

   ```bash
   python3 -m venv .venv
   ```

   Turn it on:

   ```bash
   source .venv/bin/activate
   ```

   Your prompt should now start with `(.venv)`. On Windows, use `python` instead of `python3`, and `.venv\Scripts\activate` to turn it on.

4. Install the packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Load the four laws. Keep Ollama open for this step. The PDFs are already in the `corpus` folder:

   ```bash
   python -m app.load_laws
   ```

   This took about 35 seconds on the test computer. It prints a count for each law. The last line should be `Intermediary Rules | in force | 23`.

6. Start the app. Keep this terminal open while you use it:

   ```bash
   python -m uvicorn app.main:app
   ```

7. Open <http://127.0.0.1:8000> in your browser, type a question and click **Ask**.

To stop the app, press Ctrl+C in the terminal. To start it again later, open Ollama, go to the project folder in a terminal, and run these two commands:

```bash
source .venv/bin/activate
```

```bash
python -m uvicorn app.main:app
```

## Questions to try

| Question | What to expect |
|---|---|
| What is the punishment for identity theft? | An answer citing IT Act, Section 66C |
| How soon must a personal data breach be reported to the Data Protection Board? | An answer citing DPDP Rules, Rule 7, with a warning that it is not yet in force |
| Is section 66A still valid? | It is no longer law, with a warning that it is omitted |
| What is the penalty under the DPDP Act for not taking reasonable security safeguards? | Up to 250 crore rupees, citing DPDP Act, Schedule, with a warning that it is not yet in force |
| Does the IT Act apply to a will? | No, citing IT Act, First Schedule |
| What is the punishment for murder? | No answer, because these laws don't cover it |

Most answers took up to about 30 seconds on the test computer, and one took about a minute.

## Using the app

### Keep research for a matter

1. Open **Research threads**, type a name for the matter and click **Start thread**.
2. Ask questions inside the thread. Each answer is saved, and so is each refusal.
3. Click **Pin** beside a section that matters.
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

## How it works

1. `app/load_laws.py` reads the PDFs, splits them into sections and smaller pieces, and saves them in a SQLite database. The `bge-m3` model turns each piece into numbers that represent its meaning.
2. When you ask a question, `app/search.py` runs a keyword search and a search by meaning, then takes results from each in turn until it has ten pieces.
3. `app/answer.py` sends those pieces and the question to the model, checks the citations in the reply and adds any warnings.
4. `app/main.py` shows the result in the browser. `app/threads.py` saves threads, answers and pins.
5. `app/upload.py` reads a law you add, splits it into sections and refuses files it can't use.

[docs/ISSUES.md](docs/ISSUES.md) describes the problems I ran into and how I fixed them.

## Test questions

[evaluation/questions.csv](evaluation/questions.csv) has 40 questions with the section that should be cited, and 10 questions the app should refuse. To check that search finds the right section, run this with Ollama open:

```bash
python -m app.questions
```

Search finds the expected section for 39 of the 40. This measures search only. The accuracy of the written answers has not been measured yet.

## Known limits

- The citation check proves that the cited place exists. It can't prove that the model understood it, so read the linked section before relying on an answer.
- An answer can be incomplete, for example by leaving out a condition or an exception.
- The IT Act Second Schedule (electronic signature methods) and the Intermediary Rules appendix (code of ethics) are not loaded yet.
- Laws come in many layouts, so a law you add may not split perfectly. If its headings are in the margin, the app uses the first words of the section as the heading.
- Some section texts still contain page numbers or footnotes from the PDF.
- There is no login yet. With the commands above, the app opens only on your own computer.
- Research threads can't be renamed or deleted yet.
- The "in force" labels are typed in by hand from the official notifications. Most of the DPDP Act starts in May 2027, and the labels will need updating then.

## Planned next

- A page that runs the test questions and shows the accuracy of the answers
- Automatic tests, login, a settings file, a usage log and a one-command install

## If something goes wrong

| Problem | What to do |
|---|---|
| The page says "Ollama did not answer" | Check that Ollama is open and that `ollama list` shows `qwen3:8b` and `bge-m3` |
| A connection error or "404 Not Found" when loading the laws | Check that Ollama is open and that `ollama list` shows `bge-m3`, then run step 5 again |
| "No answer found" with no sections listed | The laws are not loaded. Run step 5 |
| You want to load the four laws again | Run step 5 again. Your threads, answers and pins are kept |
| "This file has almost no English text to read" when adding a law | The PDF is probably a scan. Find a version whose text you can select with the mouse |
| "Address already in use" | Another program is using port 8000. Add `--port 8001` to the command in step 6 and open <http://127.0.0.1:8001> |
| "No module named ..." | Go to the project folder, turn on the virtual environment (step 3), then repeat step 4 |
| `ollama` or `python3` is "not found" | Install it from the links under "What you need", then open a new terminal |

## Remove it

Delete the project folder. This also deletes your saved threads, which are in `data/library.db`. To delete the models as well, run `ollama rm qwen3:8b bge-m3`.
