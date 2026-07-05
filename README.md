# LLM-Based Job Application Email Agent

This project is an AI-powered Job Application Email Agent built with Python and an LLM.  
The agent analyzes a user's resume and a job posting, then generates a professional, personalized, and persuasive job application email draft.

The main goal of this project is to help users create high-quality application emails by matching their resume with the requirements of a specific job posting.

## Features

- Reads resume information from:
  - `resume.txt`
  - `.txt`, `.pdf`, or `.docx` resume files
  - Manually pasted resume text

- Accepts job postings from:
  - `job_posting.txt`
  - A job posting URL
  - Manually pasted job posting text

- Uses an LLM-powered agent to:
  - Analyze the resume
  - Understand the job posting
  - Match relevant skills, projects, education, and experience
  - Generate a professional job application email draft

- Creates:
  - Email subject
  - Email body

- Opens the generated draft in:
  - Gmail
  - Outlook
  - Default email application

- Does not send emails automatically.
- Keeps the OpenAI API key secure using a `.env` file.

## Project Purpose

Writing a strong job application email can be difficult, especially when trying to highlight the most relevant parts of a resume for a specific job posting.

This agent solves that problem by reading both the resume and the job description, identifying the most relevant qualifications, and generating a customized email draft. The email is written in a professional, warm, and motivated tone while avoiding exaggeration or unsupported claims.

## How It Works

The application follows this workflow:

1. The user provides a resume.
2. The user provides a job posting as text, file content, or URL.
3. The agent analyzes the resume and the job posting.
4. The agent generates a personalized job application email draft.
5. The user can save the draft as a text file.
6. The user can open the draft in Gmail, Outlook, or the default email app.
7. The email is not sent unless the user manually clicks the Send button.

## Project Structure

```text
job-application-agent/
│
├── app.py
├── resume.txt
├── job_posting.txt
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Technologies Used

- Python
- OpenAI Agents SDK
- OpenAI API
- BeautifulSoup
- Requests
- pypdf
- python-docx
- python-dotenv

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/job-application-agent.git
```

Go to the project folder:

```bash
cd job-application-agent
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment:

For Windows:

```bash
.venv\Scripts\activate
```

For macOS or Linux:

```bash
source .venv/bin/activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root.

Use `.env.example` as a reference:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

Your real `.env` file should look like this:

```env
OPENAI_API_KEY=your_real_openai_api_key
```

## Important Security Note

Do not commit your `.env` file to GitHub.

The `.env` file contains your private OpenAI API key.  
It should stay only on your local machine.

The `.gitignore` file should include:

```gitignore
.env
.venv/
__pycache__/
*.pyc
application_email_draft.txt
resumes/
```

## Usage

Run the application:

```bash
python app.py
```

The program will first ask how you want to provide the resume:

```text
1 - Read from resume.txt
2 - Provide a resume file path (.txt, .pdf, .docx)
3 - Paste resume text into the terminal
```

Then it will ask how you want to provide the job posting:

```text
1 - Read from job_posting.txt
2 - Provide a URL
3 - Paste job posting text into the terminal
```

After analyzing the resume and job posting, the agent will generate:

- Email subject
- Email body

The program will also ask whether you want to save the draft to a file and whether you want to open it in Gmail, Outlook, or your default email application.

