# TalentLens – AI Resume Parser

I built TalentLens to compare PDF and Word resumes with a job description in a browser. Say you’re hiring a data analyst. One applicant lists SQL under Skills. Another mentions writing SQL queries for a weekly sales report. I wanted the parser to look in both places and show what each applicant brings to the role.

[Setup](#setup) · [How to use the parser](#how-to-use-the-parser) · [Reading the results](#reading-the-results) · [Troubleshooting](#troubleshooting)

## Before you start

You’ll need Python 3.11 or later, an internet connection and a [Groq API key](https://console.groq.com/keys). Start with fictional resumes. Even when you run TalentLens locally, it sends the job description and the full text of each selected resume to Groq. It sends the extracted details, including contact information, again for scoring.

**app.py** runs the Streamlit app. You can change the job description, upload resumes and download reports from your browser.

## Setup

On GitHub, choose **Code → Download ZIP** and extract the archive. Open a terminal in the folder containing **app.py**. If you already have the project on your computer, open that folder directly.

If you’re using [uv](https://docs.astral.sh/uv/getting-started/installation/) with the full project, skip the table and set up your key below. Otherwise, create a virtual environment, run the activation command for your terminal and install the dependencies.

| Task | Command |
| --- | --- |
| Create the environment | `python -m venv .venv` |
| Activate in Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Activate in Windows Command Prompt | `.venv\Scripts\activate.bat` |
| Activate in Bash or Zsh on macOS or Linux | `source .venv/bin/activate` |
| Install the dependencies | `python -m pip install streamlit groq python-dotenv "pydantic>=2,<3" pypdf "python-docx>=1.2.0"` |

Create a plain text file named **.env** beside **app.py**. Save the following line in it, replacing the placeholder with your own key. You can skip this step if you’ve already set the **GROQ_API_KEY** environment variable.

**GROQ_API_KEY=your_groq_api_key_here**

Keep credentials, resumes and reports out of GitHub. Add `.env`, `.venv/`, `.streamlit/secrets.toml`, `resumes/`, `talentlens_candidates.csv` and `talentlens_report.json` on separate lines in `.gitignore`. Check which files Git is tracking before you commit.

<details>
<summary><strong>Deploying TalentLens on Streamlit Community Cloud</strong></summary>

1. Push **app.py**, **README.md**, **pyproject.toml**, **uv.lock**, **.python-version**, **src/** and **.gitignore** to GitHub. Include **.streamlit/config.toml** to keep the theme.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/), select **Create app** and choose your repository and branch. Enter **app.py** as the file path if it’s at the repository root.
3. Under **Advanced settings**, choose Python 3.11. In **Secrets**, enter `GROQ_API_KEY = "your_groq_api_key_here"` with your own key.
4. Save and deploy. Check [who can access the app](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app) before sharing the link. Anyone who runs an analysis uses your Groq API quota.

</details>

## How to use the parser

1. **Start the app.** In your terminal, run `python -m streamlit run app.py --server.address 127.0.0.1`. If you’re using uv with **pyproject.toml** and **uv.lock**, run `uv run --locked streamlit run app.py --server.address 127.0.0.1` instead. Keep the terminal open and visit [http://127.0.0.1:8501](http://127.0.0.1:8501) or the address Streamlit prints.
2. **Choose a job description.** Keep the sample Software Development Engineer role for a first run or paste your own posting under **Define the role**.
3. **Add your resumes.** Upload one or more PDF or DOCX files. The app also selects supported files in the **resumes** folder beside **app.py** by default. Clear the folder checkbox to analyze only your uploads.
4. **Compare the candidates.** Check the file count and click **Analyze resumes**. When the results appear, expand a candidate’s name to review their work history, skills and match assessment.

For another run, change the job description or the files and click **Analyze resumes** again. Each run processes every selected file, so download any results you want to keep first. Press **Ctrl+C** in the terminal to stop the app.

## Reading the results

The **Extracted role profile** shows which skills the model considers required or preferred, along with experience and education requirements. Check these against the job posting before you read the scores.

Under **Candidate matches**, the app lists resumes from highest to lowest score. For these four fictional applicants to the data analyst role, the summary would show **4** resumes analyzed, **92%** as the highest match and **78%** as the average.

| Rank | Name | Score |
| --- | --- | ---: |
| 1 | Asha | 92% |
| 2 | Ravi | 84% |
| 3 | Maya | 74% |
| 4 | Dev | 62% |

Asha’s 92% is the model’s estimate of how closely her resume matches the role. Scores can vary between runs. If the assessment says Ravi lacks SQL, check his projects and work history for evidence the model may have missed.

Choose **Download candidate CSV** for a spreadsheet with names, filenames, scores and assessments. Choose **Download full JSON report** to keep the extracted job requirements and candidate profiles as well.

## Troubleshooting

| Issue | What to check |
| --- | --- |
| The app says GROQ_API_KEY is missing | Check the spelling and value in **.env**, then restart Streamlit. On Community Cloud, check **Secrets**. |
| The Analyze resumes button is disabled | Enter a job description and select at least one supported file. |
| More resumes appear than you uploaded | Clear the folder checkbox. A file selected from the folder and uploaded separately counts twice. |
| A PDF has no readable text | Try selecting a sentence in the PDF. An image-only scan may need optical character recognition (OCR) first. |
| A candidate is missing from the results | Look for a warning with the filename below the results. The app continues with the other resumes if one file fails. |
| Scores still reflect the previous role | Click **Analyze resumes** again after editing the job description. |

## How the parser works

| Stage | What happens |
| --- | --- |
| Configuration | The app reads the Groq key from the environment, a local **.env** file or Streamlit secrets. |
| Job analysis | Groq runs GPT-OSS 20B (`openai/gpt-oss-20b`) to identify skills, responsibilities and qualifications. |
| Document reading | pypdf extracts text from PDFs. python-docx reads paragraphs and tables in Word documents. |
| Resume analysis | The model extracts skills, jobs, internships, education, projects and certifications. Pydantic checks the structure of the responses. |
| Comparison | The model scores each resume from 0 to 100. Python sorts the results from highest to lowest, and Streamlit displays them. |

A successful run with ten resumes makes 21 model requests before retries. One request analyzes the job and each resume takes two more requests, one for parsing and one for comparison.

## Current limitations and future plans

TalentLens can’t read an image-only PDF. I’d like to add support for scanned resumes and remove contact details before sending a profile for scoring.

The model assigns scores without a fixed formula. I’d like to make each score easier to check by showing which lines in the resume support each match and how much each requirement counts.
