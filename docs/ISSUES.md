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

## Still open

- **Unlawful content question:** the law says three hours, in Rule 3(1)(d). The app first answered 72 hours. After fix 4, a test copy answered three hours but cited "Rule 3(d)". Plan: split long sections into chunks.
- **Slow answers:** that question took more than a minute because Rule 3 is very long. Plan: chunks.
- **"Customer data leaked" does not find Section 43A:** keyword search needs matching words. Plan: add search by meaning (embeddings).
- **Incomplete answer on Section 43A:** it left out "sensitive" and "negligent". Plan: add it to the evaluation questions.
- **Missing text:** the DPDP Act penalty table and other schedules are not loaded properly yet.
