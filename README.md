# Resume Parser with Use of AI

I built this Python project to compare PDF and Word resumes with a job description. Someone might list Python under Skills or mention it only in a project where they built a web app. The parser looks across the whole resume so it can pick up either kind of evidence.

[Setup](#setup) · [How to use the parser](#how-to-use-the-parser) · [Reading the results](#reading-the-results) · [Troubleshooting](#troubleshooting)

## Before you start

You’ll need Python 3.10 or later, an internet connection and a Groq API key. Start with fictional resumes. The script sends the full resume text to Groq for parsing and sends the extracted details, including contact information, again for scoring.

This README explains the project. The Python script runs it. The examples below use **main.py** as the script name. If yours has a different name, use that filename in the commands.

## Setup

Download the repository from GitHub using **Code → Download ZIP**, extract it and open a terminal in the folder containing the Python script. If you already have the project on your computer, open that folder directly.

Create a virtual environment, run only the activation command for your terminal, then install the dependencies.

| Task | Command |
| --- | --- |
| Create the environment | python -m venv .venv |
| Activate in Windows PowerShell | .\.venv\Scripts\Activate.ps1 |
| Activate in Windows Command Prompt | .venv\Scripts\activate.bat |
| Activate in Bash or Zsh on macOS or Linux | source .venv/bin/activate |
| Install the dependencies | python -m pip install groq python-dotenv "pydantic>=2,<3" pypdf python-docx |

Create a plain text file named **.env** beside main.py. Save the following line in it, replacing the placeholder with your own key.

**GROQ_API_KEY=your_groq_api_key_here**

Keep your key and resumes out of GitHub. Add .env, .venv/, \_\_pycache\_\_/ and resumes/ on separate lines in .gitignore. Check that Git isn’t already tracking those files before you commit.

## How to use the parser

1. **Choose a job description.** For a first run, keep the Amazon SDE-I example in main.py. To use a different role, find **job_description** and replace only the text between the triple quotation marks. Save the script.
2. **Add your resumes.** Create a folder named **resumes** beside main.py. Place text-based PDF or DOCX files directly inside it. The script skips subfolders. One file is enough to test the parser. Use at least four to see two separate groups.
3. **Run the script.** In the terminal, type **python main.py** and press Enter. Keep the terminal open while the script prints each filename and score.
4. **Review the results.** Once all files have been processed, scroll to the two summary groups. Copy any results you want to keep because the script doesn’t save a report.

For another run, change the job description or replace the files in resumes, then run **python main.py** again. If you’ve opened a new terminal, activate the virtual environment first. Each run processes every supported file in the folder again.

## Reading the results

The first two lines show the minimum experience and education requirements. The sample posting doesn’t specify either, so you may see **None** and **[]**.

The final summary shows the two highest and two lowest scores. Here’s a fictional example with the individual comments left out.

| Group | Name | Score |
| --- | --- | ---: |
| Top two | Asha | 88% |
| Top two | Ravi | 81% |
| Lowest two | Maya | 67% |
| Lowest two | Dev | 54% |

An 88% score is the model’s estimate of how closely Asha’s resume matches the role. There’s no fixed formula, so the score can change between runs. If a skill appears to be missing, check the original resume and confirm that the job actually requires it.

## Troubleshooting

| Issue | What to check |
| --- | --- |
| ValueError with the message “api error” | Check that .env contains a value for GROQ_API_KEY. |
| FileNotFoundError | Check that the terminal is open in the folder containing resumes. |
| Empty candidate lists | Check that PDF or DOCX files are directly inside resumes. |
| Pydantic validation error | Check the model response for missing fields or unexpected data types. |
| Same name in both groups | With fewer than four resumes, the highest and lowest groups overlap. |
| Blank or incomplete resume text | Check whether you can select the text in the PDF. Scans may need optical character recognition first. |
| Long pauses between files | The script waits twice for five seconds per resume, in addition to the time spent on API requests. |

## How the parser works

| Stage | What happens |
| --- | --- |
| Configuration | python-dotenv loads the Groq API key from .env. |
| Job analysis | GPT-OSS 20B identifies skills, responsibilities and qualifications through the Groq API. |
| Document reading | pypdf reads PDF text. python-docx reads paragraphs and tables in DOCX files. |
| Resume analysis | The model extracts skills, work history, internships, education, projects and certifications. Pydantic checks the structure of the responses. |
| Comparison | The model compares each parsed resume with the job description. Python sorts the scores from highest to lowest. |

A run with ten resumes makes 21 model requests before retries. One request analyzes the job, and each resume takes two more requests for parsing and comparison. The built-in pauses add 100 seconds to that run.

## Current limitations and future plans

One unreadable file can interrupt the whole batch. I’d like to save results after each resume, flag files that need a second look and add support for scanned PDFs.

I’d also like to remove contact details before comparison and make the scores easier to check by using a consistent formula and showing the lines from each resume that support a match.
