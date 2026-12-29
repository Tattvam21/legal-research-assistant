# Issues we faced and how we solved them

Each entry says what went wrong, why, and what fixed it.

## Reading the laws (PDF and parser)

### 1. The parser missed sections of the IT Act
- **Problem:** the first version found only 87 of 125 sections.
- **Cause:** the PDF writes headings in several ways: footnote marks before the number (`3[43A.`), omitted sections ending in `.]`, and headings split over two lines.
- **Fix:** we extended the pattern in `parser.py` step by step (87, 102, 109, 125) and joined two-line headings.
- **Check:** all 125 match the Act's own contents list, in order.

### 2. Section 66A was read as "266A"
- **Cause:** the footnote number 2 was stuck to the front of 66A.
- **Fix:** `clean_it_act` replaces `266A. [` with `66A. [`.

### 3. The DPDP Act needed its own parser
- **Problem:** its headings are printed in the page margin, not above the text. The first version found 35 of 44 sections.
- **Fix:** `dpdp_act.py` uses text size and position to find the margin headings, and starts each section on a new line.
- **Check:** 44 of 44 sections, all with headings.

### 4. Old, replaced law was mixed into the current law
- **Problem:** footnotes in the Intermediary Rules quote law that has been replaced, such as the old "thirty-six hours" in Rule 3(1)(d). We stored it as current law.
- **Fix:** `read_pdf(path, smallest=11)` drops small print for that PDF only. In the IT Act, small print also holds real words, so we keep it all there.
- **Check:** in a test copy, the footnotes were gone and all 23 rules were still found.

### 5. Removing the footnotes lost Rules 3A and 4 (found in testing)
- **Cause:** the line breaks were removed with the footnotes, so these headings joined the line above.
- **Fix:** drop the footnote text but keep its line break.

## Loading and database

### 6. The wrong PDF was loaded as the IT Act
- **Problem:** the app refused a question it should answer, and listed "IT Act Section 3, Due diligence by an intermediary".
- **Cause:** the changed line was put in `load_it_act` instead of `load_intermediary_rules`. Python showed no error because the code was valid.
- **Fix:** corrected both functions and rebuilt the library.
- **Check:** the IT Act is back to 125 sections (109 in force, 16 omitted).
- **Lesson:** the citation checker is only as good as the loaded data. Compare the counts after every load.

## Answers and citations

### 7. The AI did not always say that a law is not yet in force
- **Cause:** the prompt asked for it, but the AI ignored it.
- **Fix:** `add_warnings` in `answer.py` adds the warning in code.
- **Lesson:** if something must always happen, do it in code, not in the prompt.

### 8. The same number exists in more than one law
- **Problem:** "Section 3" and "Rule 3" are different, so checking the number alone is not enough.
- **Fix:** the checker compares law, unit and number together, such as (DPDP Rules, Rule, 7).

### 9. Rules were shown as "Section 7" on the web page
- **Fix:** each law stores its unit ("Section" or "Rule"), and the page shows it.

## Setup

### 10. Packages were "not found"
- **Cause:** the terminal used Conda's Python, not the project's `.venv`.
- **Fix:** run `source .venv/bin/activate` first, then use `python -m ...`.

### 11. "Address already in use" when starting the web page
- **Cause:** the old server was paused with Ctrl+Z, so it still held port 8000.
- **Fix:** end the old process. Stop the server with **Ctrl+C**, not Ctrl+Z.

### 12. The DPDP Act start dates came from an unofficial website
- **Problem:** the Act does not give its own start dates, and the government site blocked the automated download.
- **Fix:** the official notification, G.S.R. 843(E) of 13 November 2025, was downloaded by hand and compared with our lists in `load_laws.py`.
- **Check:** every date matched, so no code changed.

## Search and citations (Day 2)

### 13. Long rules made answers slow and citations vague
- **Problem:** the unlawful content question took more than a minute and cited "Rule 3(d)", which does not exist.
- **Fix:** search now returns small pieces, each with its exact place, and the checker verifies that place.
- **Check:** the app answers three hours and cites Rule 3(1)(d).

### 14. Keyword search missed questions worded differently from the law
- **Problem:** "What is an intermediary?" was refused, and "customer data leaked" did not find Section 43A.
- **Fix:** we added search by meaning with `bge-m3` and take results from both searches in turn.
- **Check:** both questions are now answered from the right section.

### 15. The penalty table's columns came out in the wrong order
- **Cause:** the PDF does not store the table row by row.
- **Fix:** `parse_schedule` in `dpdp_act.py` uses the position of each text on the page to rebuild the rows.

### 16. The checker accepted a citation it had not fully checked
- **Problem:** the AI cited "First Schedule, item 4", and "item 4" was never checked.
- **Fix:** the whole citation must now match the expected format. If it does not, the app asks the AI once more, then refuses.

## Library, uploads and threads (Day 3)

### 17. Reloading the laws would have deleted saved research
- **Problem:** loading twice gave "UNIQUE constraint failed", so the only way to reload was to delete the whole database.
- **Fix:** `save_law` replaces one law at a time and keeps its id. Nothing is saved until the end, so a failed load leaves the old law as it was.
- **Check:** after a reload, the counts were the same and the saved thread was still there.

### 18. A list of books was accepted as a law
- **Problem:** the wrong PDF was uploaded by mistake, and the app added its numbered book list as four "rules".
- **Cause:** the upload only looked for lines numbered 1, 2, 3.
- **Fix:** a file must use "shall" or "must" at least twice. A law that was added can also be removed from the library page.

### 19. The first new law had untidy headings
- **Problem:** all 31 sections of the RTI Act were found, but headings ran into the text and stray marks such as `@` and `%` appeared.
- **Cause:** this PDF uses a short hyphen after headings, prints each heading twice and contains codes from the system that made it.
- **Fix:** general rules in `upload.py` for both kinds of dash, repeated headings, lines with no letters or numbers, and chapter titles.
- **Check:** 31 clean sections, and the question about the 30-day limit is answered from Section 7(1).

### 20. The same question was saved twice
- **Problem:** two copies of one answer were saved 2 seconds apart.
- **Cause:** a double click. The page gave no sign that it was working.
- **Fix:** `app.js` turns the button off after the first click and shows "Please wait...". A saved answer can also be removed.

## Evaluation, login and install (Day 4)

### 21. The first full test showed five wrong citations
- **Problem:** with `qwen3:8b`, 35 of 40 answers cited the expected section. For example, a question about using someone else's password cited Section 66B instead of 66C.
- **Fix:** we ran the same questions on the smaller `qwen3:4b-instruct`. It got 37 of 40, was about twice as fast and is half the download, so it is now the default.
- **Check:** a second run gave the same score. Both models refused all 10 questions they should refuse.

### 22. A correct answer about Section 66A was refused
- **Problem:** the smaller model answered correctly, but the app showed "No answer found".
- **Cause:** the law says "s. 2" and the model wrote "section 2". The checker did not know that these are the same, so it treated the number as invented.
- **Fix:** the `MENTION` pattern in `answer.py` now also reads "s.".
- **Check:** the question is answered, and invented numbers are still blocked. An automatic test covers this.

### 23. Library search crashed when Ollama was closed
- **Cause:** only the question pages handled this error.
- **Fix:** the library page now shows a message that says what to check.

### 24. The app in Docker could not reach Ollama at "localhost"
- **Cause:** inside a container, `localhost` is the container itself.
- **Fix:** `compose.yaml` passes the address `host.docker.internal`, which is the computer that runs Docker.

### 25. Port 8000 was already used by another project
- **Fix:** the port can be changed with `APP_PORT`. The README shows how on Windows and Mac.

### 26. The time limit was too short for a computer without a graphics card
- **Problem:** without its graphics chip, the test computer needed up to 55 seconds for one answer. A slower laptop could pass the old limit of 180 seconds.
- **Fix:** the limit is now 600 seconds.

### 27. Saved answers showed a time 5 and a half hours too early
- **Cause:** the app shows local time, but a Docker container has no local time and uses UTC.
- **Fix:** `compose.yaml` sets the time zone to Indian time. The database always stored UTC, so old answers also show the right time now.

### 28. Titles had stray brackets and footnote numbers
- **Problem:** Section 66A was shown as "[Punishment for sending offensive messages", and 28 other titles had similar marks.
- **Cause:** the official PDFs put omitted and changed words in brackets, often with a footnote number.
- **Fix:** `tidy` in `load_laws.py` cleans the title after the status is set, because the bracket shows that a section was omitted.
- **Check:** no status changed, and the test questions gave the same score, 37 of 40.

## Windows test (Day 5)

### 29. Docker Desktop did not install on Windows
- **Problem:** the installer closed, and `docker` was "not recognized".
- **Cause:** Docker's log said that the Windows feature "Virtual Machine Platform" was off. The per-user installation is not allowed to turn it on.
- **Fix:** run `wsl --install --no-distribution` as administrator, restart, and choose the all-users installation. The README now says this before the Docker step.

### 30. Drive C was too small
- **Cause:** Docker, Ollama and the models all go to drive C by default.
- **Fix:** the README now shows how to put them on another drive.

## Answer review (Day 5)

### 31. A high score hid incomplete answers
- **Problem:** 37 of 40 answers cited an expected section. An AI-assisted review of the same answers against the law found 28 correct, 8 incomplete and 4 wrong.
- **Cause:** the small model gives the main rule and often leaves out the exception. In the answer about website liability it changed "or" to "and".
- **Tried:** instructions that ask for exceptions. A broad one completed most of the weak answers, but it added a false paragraph and turned a refusal into a wrong "No". A narrow one completed three answers, but made two others worse, and the score fell to 36 of 40.
- **Decision:** the instructions stay as they are. The README gives these numbers and tells the reader to open the cited section.

## Still open

- **Real citation, wrong meaning:** the checker proves that a place exists, not that the AI understood it.
- **Incomplete answers:** the breach reporting answer can leave out the first notice, which is due without delay. A broad question about penalties for not protecting personal data can leave out the DPDP Act penalty.
- **Missing text:** the IT Act Second Schedule and the Intermediary Rules appendix are not loaded.
- **Search misses one test question:** the question about the longest time to respond to a data protection grievance needs DPDP Rules, Rule 14. Search ranks it 13th, and only the top 10 are used.
- **Three test questions are wrong:** the time to appeal a Board order and sending a complaint to mediation are refused. The grievance question is answered from the wrong law.
- **Wrong condition:** the answer about when a website is not liable joins two conditions of IT Act, Section 79(2) with "and". The law says "or".
- **The score checks the section, not the wording:** answers still have to be read by hand.
- **Not tested on Linux:** the app was tested on an Apple M4 Mac and installed on one Windows 11 PC.
- **Uploaded laws:** schedules are not added, and an unusual layout may not split perfectly.
