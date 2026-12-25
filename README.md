# Legal research assistant for Indian IT and data protection law

Ask a question about Indian IT or data protection law and get an answer that names the section it came from. The app answers only from the four laws it holds. If they don't cover the question, it says so and lists the closest sections.

It is meant for law-firm associates. The AI model runs on your own computer, so questions are not sent to an outside service.

This is work in progress on a five-day project. It is a research aid and does not give legal advice.

## What works now

- Four laws are loaded from official PDFs and split into 224 sections, rules and schedules.
- Search looks for the words in your question and also for text with a similar meaning.
- Before showing an answer, the code checks that every place it cites, such as Rule 3(1)(d), is in the text the search found. If the check fails, it asks the model once more, then refuses to answer.
- Answers warn you when a cited section has been removed or is not fully in force.
- Each result links to the full text of the section.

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
- An internet connection for the setup. After that, the app works without one

I tested the setup on an Apple M4 Mac with 32 GB of memory, using Python 3.11 and 3.14. I have not tested it on Windows or Linux.

## Set it up

1. Unzip the file. Open a terminal and go to the unzipped folder, the one that contains this README. If it is in your Downloads folder:

   ```bash
   cd ~/Downloads/legal-research-assistant
   ```

   Check your Python version. It must be 3.11 or newer:

   ```bash
   python3 --version
   ```

2. Install Ollama and open it. Then download the model that writes the answers (5.2 GB):

   ```bash
   ollama pull qwen3:8b
   ```

   Download the model used for search by meaning (1.2 GB):

   ```bash
   ollama pull bge-m3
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

## How it works

1. `app/load_laws.py` reads the PDFs, splits them into sections and smaller pieces, and saves them in a SQLite database. The `bge-m3` model turns each piece into numbers that represent its meaning.
2. When you ask a question, `app/search.py` runs a keyword search and a search by meaning, then takes results from each in turn until it has ten pieces.
3. `app/answer.py` sends those pieces and the question to the model, checks the citations in the reply and adds any warnings.
4. `app/main.py` shows the result in the browser.

[docs/ISSUES.md](docs/ISSUES.md) describes the problems I ran into and how I fixed them.

## Known limits

- The citation check proves that the cited place exists. It can't prove that the model understood it, so read the linked section before relying on an answer.
- An answer can be incomplete. For example, the breach reporting answer can give the 72-hour report but leave out the first notice, which is due without delay.
- The IT Act Second Schedule (electronic signature methods) and the Intermediary Rules appendix (code of ethics) are not loaded yet.
- The "in force" labels are typed in by hand from the official notifications. Most of the DPDP Act starts in May 2027, and the labels will need updating then.

## Planned next

- Saved research threads for each client matter, with a printable note
- A 40-question accuracy test, automatic tests, login and a one-command install

## If something goes wrong

| Problem | What to do |
|---|---|
| The page says "Internal Server Error" after you ask a question | Check that Ollama is open and that `ollama list` shows `qwen3:8b` and `bge-m3` |
| A connection error or "404 Not Found" when loading the laws | Check that Ollama is open and that `ollama list` shows `bge-m3`, then run step 5 again |
| "No answer found" with no sections listed | The laws are not loaded. Run step 5 |
| "UNIQUE constraint failed" when loading the laws | They are already loaded. To reload them, delete `data/library.db` and run step 5 again |
| "Address already in use" | Another program is using port 8000. Add `--port 8001` to the command in step 6 and open <http://127.0.0.1:8001> |
| "No module named ..." | Go to the project folder, turn on the virtual environment (step 3), then repeat step 4 |
| `ollama` or `python3` is "not found" | Install it from the links under "What you need", then open a new terminal |

## Remove it

Delete the project folder. To delete the models as well, run `ollama rm qwen3:8b bge-m3`.
