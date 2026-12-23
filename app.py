import csv
import io
import json
import os
from pathlib import Path
from typing import Any

import streamlit as st
from docx import Document
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field
from pypdf import PdfReader


load_dotenv()
MODEL = "openai/gpt-oss-20b"


class JobProfile(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_experience: float | None = None
    education_requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = Field(default_factory=list)


class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    skills: list[str] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    score: float = Field(ge=0, le=100)
    details: dict[str, Any] = Field(default_factory=dict)


def ask_json(client: Groq, system_prompt: str, user_prompt: str) -> dict[str, Any]:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The model returned an empty response.")
    return json.loads(content)


def extract_job(client: Groq, description: str) -> JobProfile:
    schema = JobProfile.model_json_schema()
    data = ask_json(
        client,
        f"Extract job requirements. Return only JSON matching this schema: {schema}. Do not invent details; use null for unknown experience and empty lists for missing list data.",
        f"Job description:\n{description}",
    )
    return JobProfile.model_validate(data)


def extract_resume(client: Groq, text: str) -> Resume:
    schema = Resume.model_json_schema()
    data = ask_json(
        client,
        f"You are a resume parser. Extract information by meaning, including internships and skills mentioned in projects or work. Do not invent information. Return only JSON matching this schema: {schema}",
        f"Resume text:\n{text}",
    )
    return Resume.model_validate(data)


def score_resume(client: Groq, job: JobProfile, resume: Resume) -> MatchResult:
    schema = MatchResult.model_json_schema()
    data = ask_json(
        client,
        f"Compare candidate with job requirements. Return JSON matching this schema: {schema}. Set score to a number from 0 to 100. Put candidate name, matching skills, missing important skills, whether experience requirement is met, and a concise verdict in details.",
        f"Job profile:\n{job.model_dump_json(indent=2)}\nCandidate resume:\n{resume.model_dump_json(indent=2)}",
    )
    return MatchResult.model_validate(data)


RESUME_TYPES = ["pdf", "docx"]


def read_resume(source: Any) -> str:
    stream = str(source) if isinstance(source, Path) else io.BytesIO(source.getvalue())
    extension = Path(source.name).suffix.lower()
    if extension == ".pdf":
        reader = PdfReader(stream)
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if extension == ".docx":
        document = Document(stream)
        lines = []
        for block in document.iter_inner_content():
            if hasattr(block, "rows"):
                for row in block.rows:
                    lines.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
            else:
                lines.append(block.text)
        return "\n".join(lines).strip()
    raise ValueError("Choose a PDF or Word (.docx) resume.")


def report_csv(results: list[dict[str, Any]]) -> bytes:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["name", "file", "score", "details"])
    writer.writeheader()
    for result in results:
        writer.writerow({**result, "details": json.dumps(result["details"], ensure_ascii=False)})
    return output.getvalue().encode("utf-8-sig")


st.set_page_config(page_title="TalentLens · Resume Match", page_icon="✦", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
.stApp { font-family: 'DM Sans', sans-serif; }
[data-testid="stSidebar"] { background: #111d35; }
[data-testid="stSidebar"] * { color: #eef3ff !important; }
[data-testid="stSidebar"] code { background: #233555; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { opacity: 1; }
.hero { padding: 2rem 2.2rem; border-radius: 22px; color: white; background: radial-gradient(circle at 82% 20%,#5268ff 0,#263f91 28%,transparent 29%), linear-gradient(120deg,#162644,#263e76); margin-bottom: 1.5rem; }
.hero h1 { font: 800 2.25rem 'Manrope',sans-serif; margin: 0; color: white; letter-spacing:-1px; }
.hero p { color:#cbd8f5; margin:.4rem 0 0; font-size:1rem; }
.block-container { padding-top: 2rem; max-width: 1250px; }
div[data-testid="stMetric"] { background:var(--secondary-background-color); padding:1rem 1.2rem; border:1px solid #8592ad66; border-radius:16px; box-shadow:0 4px 16px #253a5b0a; }
div.stButton > button[kind="primary"] { background:#354bc9; color:white; border:0; border-radius:10px; font-weight:700; padding:.7rem 1.2rem; }
div.stButton > button[kind="primary"]:disabled { background:#52617a; color:white; opacity:1; }
</style>
<div class="hero"><h1>TalentLens</h1><p>Resume intelligence, made clear. Compare candidate profiles against the role in minutes.</p></div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ✦ TalentLens")
    st.caption("RESUME MATCH WORKSPACE")
    st.markdown("---")
    st.markdown("**How it works**")
    st.markdown("1. Add a job description\n2. Select PDF or Word (.docx) resumes\n3. Review and export matches")
    st.markdown("---")
    st.caption("Your Groq API key is read from `GROQ_API_KEY` in the environment or `.env` file.")

left, right = st.columns([1.05, .95], gap="large")
with left:
    st.subheader("01 · Define the role")
    default_jd = """Software Development Engineer\n\nBuild scalable, reliable services and customer-facing products. Work with cloud-native architectures, distributed systems, microservices, CI/CD, and operational excellence.\n\nRequirements: Strong programming fundamentals, collaboration, code reviews, and clear technical communication. Experience with GenAI tools is preferred."""
    job_description = st.text_area("Job description", value=default_jd, height=310, placeholder="Paste the job description here…", label_visibility="collapsed")
with right:
    st.subheader("02 · Add resumes")
    resume_folder = Path(__file__).resolve().parent / "resumes"
    folder_files = sorted(
        path for path in resume_folder.glob("*")
        if path.is_file() and not path.name.startswith("~$")
        and path.suffix.lower().lstrip(".") in RESUME_TYPES
    )
    use_folder = st.checkbox(f"Include resumes from `resumes/` ({len(folder_files)} found)", value=True, disabled=not folder_files)
    uploads = st.file_uploader("Upload PDF or Word (.docx) resumes", type=RESUME_TYPES,
                               accept_multiple_files=True, help="Scanned documents may not contain extractable text.")
    selected_files = [(file.name, file) for file in folder_files] if use_folder else []
    selected_files.extend((file.name, file) for file in uploads)
    if selected_files:
        st.success(f"{len(selected_files)} resume{'s' if len(selected_files) != 1 else ''} ready to review")
        if use_folder and folder_files:
            st.caption("From the resumes folder: " + ", ".join(file.name for file in folder_files))
        for file in (uploads or []):
            st.markdown(f"📄 **{file.name}** · {file.size / 1024:.0f} KB")

run = st.button("✦  Analyze resumes", type="primary", disabled=not job_description.strip() or not selected_files)
if run:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GROQ_API_KEY")
        except Exception:
            api_key = None
    if not api_key:
        st.error("GROQ_API_KEY is missing. Add it to your .env file or Streamlit secrets, then restart the app.")
    else:
        client = Groq(api_key=api_key)
        results: list[dict[str, Any]] = []
        errors: list[str] = []
        try:
            with st.status("Understanding the role…", expanded=True) as status:
                job = extract_job(client, job_description)
                status.update(label="Role profile ready", state="complete", expanded=False)
            job_col, role_col = st.columns(2)
            with job_col:
                st.markdown("#### Extracted role profile")
                st.json(job.model_dump(), expanded=False)
            progress = st.progress(0, text="Starting resume analysis")
            for index, (file_name, source) in enumerate(selected_files):
                try:
                    text = read_resume(source)
                    if not text:
                        raise ValueError("No readable text found. Check whether the document is empty or scanned.")
                    resume = extract_resume(client, text)
                    match = score_resume(client, job, resume)
                    results.append({"name": resume.name or file_name, "file": file_name, "score": match.score, "details": match.details, "resume": resume.model_dump()})
                except Exception as exc:
                    errors.append(f"{file_name}: {exc}")
                progress.progress((index + 1) / len(selected_files), text=f"Analyzed {index + 1} of {len(selected_files)} resumes")
            results.sort(key=lambda item: item["score"], reverse=True)
            st.session_state["talent_results"] = results
            st.session_state["talent_errors"] = errors
            st.session_state["talent_job"] = job.model_dump()
        except Exception as exc:
            st.error(f"Could not analyze the job description: {exc}")

results = st.session_state.get("talent_results", [])
if results:
    st.markdown("---")
    st.subheader("03 · Candidate matches")
    scores = [result["score"] for result in results]
    metric_cols = st.columns(3)
    metric_cols[0].metric("Resumes analyzed", len(results))
    metric_cols[1].metric("Highest match", f"{max(scores):.0f}%")
    metric_cols[2].metric("Average match", f"{sum(scores) / len(scores):.0f}%")
    st.markdown("")
    for rank, result in enumerate(results, start=1):
        with st.expander(f"#{rank}  ·  {result['name']}  ·  {result['score']:.0f}% match", expanded=(rank == 1)):
            info, detail = st.columns([.9, 1.1])
            with info:
                st.markdown("**Contact**")
                st.write(result["resume"].get("email") or "Email not found")
                st.write(result["resume"].get("phone") or "Phone not found")
                st.markdown("**Skills**")
                st.write(", ".join(result["resume"].get("skills", [])) or "No skills extracted")
                st.markdown("**Experience**")
                st.write(f"{result['resume'].get('total_experience_years')} years" if result["resume"].get("total_experience_years") is not None else "Not specified")
            with detail:
                st.markdown("**Match assessment**")
                st.json(result["details"], expanded=True)
                st.markdown("**Education · Projects · Certifications**")
                st.write({key: result["resume"].get(key, []) for key in ["education", "projects", "certifications"]})
                st.markdown("**Experience details**")
                st.write(result["resume"].get("experiences", []))
    export_results = [{key: result[key] for key in ["name", "file", "score", "details"]} for result in results]
    json_bytes = json.dumps({"job_profile": st.session_state.get("talent_job", {}), "candidates": results}, ensure_ascii=False, indent=2).encode("utf-8")
    dl1, dl2 = st.columns(2)
    dl1.download_button("↓  Download full JSON report", json_bytes, file_name="talentlens_report.json", mime="application/json", use_container_width=True)
    dl2.download_button("↓  Download candidate CSV", report_csv(export_results), file_name="talentlens_candidates.csv", mime="text/csv", use_container_width=True)
for error in st.session_state.get("talent_errors", []):
    st.warning(error)
