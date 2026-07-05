import json
import os
import re
import webbrowser
from pathlib import Path
from urllib.parse import urlparse, urlencode, quote

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from agents import Agent, Runner, function_tool
from pypdf import PdfReader
from docx import Document


load_dotenv()


def read_text_file(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8") as file:
        return file.read()


def read_pdf_file(file_path: str) -> str:
    reader = PdfReader(file_path)
    pages_text = []

    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages_text.append(text)

    extracted_text = "\n".join(pages_text).strip()

    if not extracted_text:
        return (
            "No readable text could be extracted from the PDF file. "
            "The file may be scanned or image-based. Please paste the resume text manually."
        )

    return extracted_text


def read_docx_file(file_path: str) -> str:
    document = Document(file_path)

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    table_texts = []

    for table in document.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                if cell.text.strip():
                    row_text.append(cell.text.strip())
            if row_text:
                table_texts.append(" | ".join(row_text))

    extracted_text = "\n".join(paragraphs + table_texts).strip()

    if not extracted_text:
        return (
            "No readable text could be extracted from the DOCX file. "
            "Please paste the resume text manually."
        )

    return extracted_text


def read_resume_file(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        return f"Resume file was not found: {file_path}"

    file_extension = path.suffix.lower()

    if file_extension == ".txt":
        return read_text_file(file_path)

    if file_extension == ".pdf":
        return read_pdf_file(file_path)

    if file_extension == ".docx":
        return read_docx_file(file_path)

    return (
        "Unsupported resume file format. "
        "Please use a .txt, .pdf, or .docx file."
    )


def save_email_draft_to_file(
    subject: str,
    body: str,
    file_name: str = "application_email_draft.txt"
) -> None:
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(f"Subject: {subject}\n\n")
        file.write(body)


def is_valid_url(url: str) -> bool:
    parsed_url = urlparse(url)
    return parsed_url.scheme in ["http", "https"] and bool(parsed_url.netloc)


def fetch_url_text(url: str) -> str:
    if not is_valid_url(url):
        return (
            "Invalid URL. Please provide a valid job posting link "
            "starting with http or https."
        )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.exceptions.RequestException as error:
        return f"Could not fetch the job posting URL. Error: {error}"

    content_type = response.headers.get("content-type", "")

    if "text/html" not in content_type:
        return (
            "The provided link does not seem to be an HTML page. "
            "Please paste the job posting text manually."
        )

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup([
        "script",
        "style",
        "noscript",
        "header",
        "footer",
        "nav",
        "form",
        "svg"
    ]):
        tag.decompose()

    page_title = (
        soup.title.string.strip()
        if soup.title and soup.title.string
        else "No page title found"
    )

    raw_text = soup.get_text(separator="\n")
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    cleaned_text = "\n".join(lines)

    if len(cleaned_text) < 500:
        return (
            "Could not extract enough job posting text from the URL. "
            "The page may require login, block automated access, "
            "or load content with JavaScript. "
            "Please paste the job posting text manually."
        )

    max_length = 12000
    shortened_text = cleaned_text[:max_length]

    return f"Page title: {page_title}\n\nJob posting text:\n{shortened_text}"


@function_tool
def fetch_job_posting_from_url(url: str) -> str:
    return fetch_url_text(url)


def clean_json_output(text: str) -> str:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()

    json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)

    if json_match:
        return json_match.group(0)

    return cleaned


def parse_agent_output(agent_output: str) -> dict:
    cleaned_output = clean_json_output(agent_output)

    try:
        data = json.loads(cleaned_output)
    except json.JSONDecodeError:
        return {
            "recipient_email": "",
            "subject": "Job Application",
            "body": agent_output.strip()
        }

    recipient_email = data.get("recipient_email", "")
    subject = data.get("subject", "Job Application")
    body = data.get("body", "")

    if recipient_email.upper() == "N/A":
        recipient_email = ""

    return {
        "recipient_email": recipient_email.strip(),
        "subject": subject.strip(),
        "body": body.strip()
    }


def open_gmail_draft(recipient: str, subject: str, body: str) -> None:
    params = {
        "view": "cm",
        "fs": "1",
        "to": recipient,
        "su": subject,
        "body": body
    }

    gmail_url = "https://mail.google.com/mail/?" + urlencode(params)
    webbrowser.open_new_tab(gmail_url)


def open_outlook_draft(recipient: str, subject: str, body: str) -> None:
    params = {
        "to": recipient,
        "subject": subject,
        "body": body
    }

    outlook_url = "https://outlook.office.com/mail/deeplink/compose?" + urlencode(params)
    webbrowser.open_new_tab(outlook_url)


def open_default_email_app_draft(recipient: str, subject: str, body: str) -> None:
    mailto_url = (
        f"mailto:{quote(recipient)}?"
        + urlencode({
            "subject": subject,
            "body": body
        })
    )

    webbrowser.open(mailto_url)


def ask_to_open_email_draft(recipient: str, subject: str, body: str) -> None:
    choice = input(
        "\nWould you like to open this draft in Gmail, Outlook, or your default email app? yes/no: "
    ).strip().lower()

    if choice != "yes":
        print("\nEmail draft was not opened.")
        return

    print("\nDetected email information:")
    print(f"Recipient: {recipient if recipient else 'Not found'}")
    print(f"Subject: {subject}")

    recipient_input = input(
        "\nEnter recipient email address "
        "(press Enter to use detected email or leave empty): "
    ).strip()

    final_recipient = recipient_input if recipient_input else recipient

    print("\nWhere would you like to open the draft?")
    print("1 - Gmail")
    print("2 - Outlook")
    print("3 - Default email app")

    provider_choice = input("\nYour choice: ").strip()

    if provider_choice == "1":
        open_gmail_draft(final_recipient, subject, body)
        print("\nGmail compose window opened. The email has not been sent.")

    elif provider_choice == "2":
        open_outlook_draft(final_recipient, subject, body)
        print("\nOutlook compose window opened. The email has not been sent.")

    elif provider_choice == "3":
        open_default_email_app_draft(final_recipient, subject, body)
        print("\nDefault email app opened. The email has not been sent.")

    else:
        print("\nInvalid choice. Email draft was not opened.")


AGENT_INSTRUCTIONS = """
You are a Job Application Email Agent.

Your task:
Analyze the user's resume and a job posting, then create a professional,
enthusiastic, creative, persuasive, and realistic job application email draft.

The resume can be provided in three ways:
1. As resume.txt
2. As a file path for a .txt, .pdf, or .docx file
3. As pasted text

The job posting can be provided in three ways:
1. As job_posting.txt
2. As a URL/link
3. As pasted text

If the job posting is provided as a URL:
- Use the fetch_job_posting_from_url tool if needed.
- Analyze the extracted job posting text.
- If the URL cannot be read properly, write a helpful email draft only if enough job information exists.

Email style requirements:
1. The email should be longer and more thoughtful than a generic application email.
2. Write 4 to 6 well-structured paragraphs.
3. Use a professional but warm and motivated tone.
4. Make the opening paragraph specific to the role or company when possible.
5. Connect the user's resume with the job requirements in a natural and persuasive way.
6. Mention relevant projects, education, skills, certificates, or experiences from the resume.
7. Add a thoughtful motivation paragraph explaining why the user is interested in the role.
8. Avoid robotic, generic, overly formal, or exaggerated language.
9. The email should feel human, confident, sincere, and suitable for a real job application.
10. Do not make the email too short.

Accuracy and safety rules:
1. Do not invent any skill, experience, certificate, project, or achievement that is not included in the resume.
2. Do not exaggerate the user's experience.
3. Do not claim senior-level expertise unless it is clearly supported by the resume.
4. Highlight only the strengths that are supported by the resume.
5. Do not present missing qualifications negatively.
6. If there are missing qualifications, emphasize willingness to learn, motivation, adaptability, and growth mindset when appropriate.
7. Do not say that the email has been sent.
8. In this version, do not send real emails. Only create an email draft.
9. If the company name and position title are available, personalize the email accordingly.
10. If an application email address is found in the job posting, include it in recipient_email.
11. If no application email address is found, set recipient_email to an empty string.
12. Write the email in the same language as the job posting unless the user asks for another language.

Very important output rule:
Return ONLY valid JSON.
Do not use markdown.
Do not add explanations.
Do not add analysis sections.
Do not include key requirements, strong matches, or points to be careful about.

The JSON must have exactly these fields:
{
  "recipient_email": "",
  "subject": "",
  "body": ""
}
"""


def create_job_application_agent() -> Agent:
    return Agent(
        name="Job Application Email Agent",
        instructions=AGENT_INSTRUCTIONS,
        tools=[fetch_job_posting_from_url]
    )


def collect_multiline_input(input_name: str) -> str:
    print(f"\nPaste the {input_name} below.")
    print("When you are finished, type END on a new line and press Enter.\n")

    lines = []

    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        lines.append(line)

    return "\n".join(lines)


def get_resume_input() -> str:
    print("\nHow would you like to provide the resume?")
    print("1 - Read from resume.txt")
    print("2 - Provide a resume file path (.txt, .pdf, .docx)")
    print("3 - Paste resume text into the terminal")

    choice = input("\nYour choice: ").strip()

    if choice == "1":
        return read_text_file("resume.txt")

    if choice == "2":
        file_path = input("\nEnter the resume file path: ").strip()
        return read_resume_file(file_path)

    if choice == "3":
        return collect_multiline_input("resume text")

    print("\nInvalid choice. The program will read from resume.txt by default.")
    return read_text_file("resume.txt")


def get_job_posting_input() -> tuple[str, str]:
    print("\nHow would you like to provide the job posting?")
    print("1 - Read from job_posting.txt")
    print("2 - Provide a URL")
    print("3 - Paste job posting text into the terminal")

    choice = input("\nYour choice: ").strip()

    if choice == "1":
        job_posting_text = read_text_file("job_posting.txt")
        return "text", job_posting_text

    if choice == "2":
        url = input("\nPaste the job posting URL: ").strip()

        if not is_valid_url(url):
            print("\nWarning: The URL format seems invalid.")

        print("\nFetching job posting from URL...")
        job_posting_text = fetch_url_text(url)

        return "text", job_posting_text

    if choice == "3":
        pasted_text = collect_multiline_input("job posting")
        return "text", pasted_text

    print("\nInvalid choice. The program will read from job_posting.txt by default.")
    job_posting_text = read_text_file("job_posting.txt")
    return "text", job_posting_text


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        print("OPENAI_API_KEY was not found.")
        print("Please add your API key to the .env file in this format:")
        print("OPENAI_API_KEY=your_openai_api_key_here")
        return

    print("\n--- Job Application Email Agent ---")

    resume_text = get_resume_input()
    job_source_type, job_source_value = get_job_posting_input()

    user_input = f"""
The user has provided the following resume and job posting information.

RESUME:
{resume_text}

JOB POSTING INPUT TYPE:
{job_source_type}

JOB POSTING DATA:
{job_source_value}

TASK:
Create a professional, enthusiastic, creative, persuasive, and realistic job application email draft.

Important rules:
- Do not invent anything that is not included in the resume.
- Do not send the email. Only create a draft.
- Make the email longer, more thoughtful, and more personalized than a generic application email.
- Return only valid JSON with recipient_email, subject, and body fields.
"""

    agent = create_job_application_agent()
    result = Runner.run_sync(agent, user_input)

    email_data = parse_agent_output(result.final_output)

    recipient = email_data["recipient_email"]
    subject = email_data["subject"]
    body = email_data["body"]

    print("\n--- GENERATED EMAIL DRAFT ---\n")
    print(f"Subject: {subject}")
    print("\nEmail Body:\n")
    print(body)

    save_choice = input(
        "\nWould you like to save this draft to a file? yes/no: "
    ).strip().lower()

    if save_choice == "yes":
        save_email_draft_to_file(subject, body)
        print("\nDraft saved to 'application_email_draft.txt'.")
    else:
        print("\nDraft was not saved.")

    ask_to_open_email_draft(recipient, subject, body)

    print("\nSecurity note: This version does not send real emails.")
    print("It only opens the generated draft in Gmail, Outlook, or your default email app.")
    print("The email will not be sent unless you manually click the Send button.")


if __name__ == "__main__":
    main()