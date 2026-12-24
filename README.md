# Legal research assistant for Indian IT and data protection law

Ask a question about Indian IT or data protection law and get an answer that names the section it came from. The app answers only from the four laws it holds. If they don't cover the question, it says so and lists the closest sections.

It is meant for law-firm associates. The AI model runs on your own computer, so questions are not sent to an outside service.

This is work in progress on a five-day project. It is a research aid and does not give legal advice.

## What works now

- Four laws are loaded from official PDFs and split into 215 sections and rules.
- Before showing an answer, the code checks that every section it cites is one the search found in the library. If the check fails, the app refuses to answer.
- Answers warn you when a cited section has been removed or is not fully in force.
- Each result links to the full text of the section.

| Law | Sections or rules |
|---|---|
| Information Technology Act, 2000 | 125 |
| Digital Personal Data Protection Act, 2023 | 44 |
| Digital Personal Data Protection Rules, 2025 | 23 |
| IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 | 23 |

## What you need

- Python 3.11 or newer
- [Ollama](https://ollama.com/download), which runs the AI model
- About 6 GB of free disk space, mostly for the model

I tested the setup on an Apple M4 Mac with 32 GB of memory, using Python 3.11 and 3.14. I have not tested it on Windows or Linux.

## Set it up

1. Install Ollama and open it. Then download the model (5.2 GB):

   ```bash
   ollama pull qwen3:8b
   ```

2. Open a terminal in the project folder, the one that contains this README. Create a virtual environment:

   ```bash
   python3 -m venv .venv
   ```

3. Turn it on:

   ```bash
   source .venv/bin/activate
   ```

   On Windows, use `python -m venv .venv` in step 2 and `.venv\Scripts\activate` here.

4. Install the packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Load the four laws. The PDFs are already in the `corpus` folder:

   ```bash
   python -m app.load_laws
   ```

   It prints a count for each law. The last line should be `Intermediary Rules | in force | 23`.

6. Start the app:

   ```bash
   python -m uvicorn app.main:app
   ```

7. Open <http://127.0.0.1:8000> in your browser.

To stop the app, press Ctrl+C in the terminal. To start it again later, repeat steps 3, 6 and 7.

## Questions to try

| Question | What to expect |
|---|---|
| What is the punishment for identity theft? | An answer citing IT Act, Section 66C |
| How soon must a personal data breach be reported to the Data Protection Board? | An answer citing DPDP Rules, Rule 7, with a warning that it is not yet in force |
| Is section 66A still valid? | It was struck down in 2015, with a warning that it is omitted |
| What is the punishment for murder? | No answer, because these laws don't cover it |

Most answers took 3 to 25 seconds on the test computer. Questions about very long rules can take more than a minute.

## How it works

1. `app/load_laws.py` reads the PDFs, splits them into sections and saves them in a SQLite database.
2. When you ask a question, `app/search.py` finds the five sections that best match its words.
3. `app/answer.py` sends those sections and the question to the model, checks the citations in the reply and adds any warnings.
4. `app/main.py` shows the result in the browser.

[docs/ISSUES.md](docs/ISSUES.md) describes the problems I ran into and how I fixed them.

## Known limits

- The citation check proves that a section exists. It can't prove that the model understood it, so read the linked section before relying on an answer.
- Search matches words. A question phrased very differently from the law may miss the right section.
- Schedules are not loaded yet, including the penalty table in the DPDP Act.
- The "in force" labels are typed in by hand from the official notifications. Most of the DPDP Act starts in May 2027, and the labels will need updating then.

## Planned next

- Search by meaning as well as by keyword, using the smaller pieces of long sections that are already saved in the database
- Saved research threads for each client matter, with a printable note
- A 40-question accuracy test, automatic tests, login and a one-command install

## If something goes wrong

| Problem | What to do |
|---|---|
| The page says "Internal Server Error" after you ask a question | Check that Ollama is open and that `ollama list` shows `qwen3:8b` |
| "No answer found" with no sections listed | The laws are not loaded. Run step 5 |
| "UNIQUE constraint failed" when loading the laws | They are already loaded. To reload them, delete `data/library.db` and run step 5 again |
| "Address already in use" | Another program is using port 8000. Add `--port 8001` to the command in step 6 and open <http://127.0.0.1:8001> |
| "No module named ..." | Turn on the virtual environment (step 3), then repeat step 4 |

## Remove it

Delete the project folder. To delete the model as well, run `ollama rm qwen3:8b`.
