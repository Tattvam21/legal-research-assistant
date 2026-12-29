# Changelog

## 1.0.0 (30 December 2026)

First release.

### Library

- Four laws are included: the IT Act 2000, the DPDP Act 2023, the DPDP Rules 2025 and the IT Intermediary Rules 2021. They are split into 224 sections, rules and schedules.
- Each section shows if it is in force, not yet in force or omitted.
- You can add another law as a PDF or HTML file, and remove it again.

### Questions and answers

- Search by words and by meaning.
- The code checks every citation before an answer is shown, and each citation links to the full text.
- If the laws do not answer a question, the app refuses and shows the closest sections.
- An answer has a warning when it cites a section that is omitted or not fully in force.

### Research threads

- Save questions and answers for each matter, pin sections and print a research note.

### Evaluation

- 50 test questions with an answer key. With the default model, 37 of 40 answers cited an expected section (92%), and all 10 questions outside these laws were refused.

### Running the app

- One command installs and starts the app with Docker. It can also run without Docker.
- Login, a health page and a usage log that does not keep the questions.
- The AI models can be changed in `settings.toml`.
- 26 automatic tests.

The known limits are listed in [README.md](README.md#known-limits).
